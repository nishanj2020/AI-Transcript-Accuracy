#!/usr/bin/env python3
"""
Flask web application for analyzing Auphonic HTML transcript files.
"""

from flask import Flask, render_template, request, jsonify, send_from_directory
import json
import re
import os
from pathlib import Path
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max file size
app.config['ALLOWED_EXTENSIONS'] = {'html', 'htm'}

# Create uploads directory if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)


def allowed_file(filename):
    """Check if file extension is allowed."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']


def extract_json_from_html(html_content):
    """Extract the JSON transcript data from the HTML script tag."""
    script_match = re.search(
        r'<script[^>]*id=["\']transcriptSourceData["\'][^>]*>(.*?)</script>',
        html_content,
        re.DOTALL | re.IGNORECASE
    )
    
    if not script_match:
        raise ValueError("Could not find transcriptSourceData script tag")
    
    json_str = script_match.group(1).strip()
    
    try:
        return json.loads(json_str)
    except json.JSONDecodeError as e:
        raise ValueError(f"Failed to parse JSON: {e}")


def format_time(seconds):
    """Format seconds as HH:MM:SS"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(round(seconds % 60))
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def get_confidence_category(confidence):
    """Categorize confidence level."""
    if confidence == 1.0:
        return 'perfect'
    elif confidence >= 0.901:
        return 'high'
    elif confidence >= 0.801:
        return 'medium'
    else:
        return 'low'


def extract_all_words(data):
    """Extract all words with their details from transcript data."""
    all_words = []
    
    transcript_versions = data.get('transcript_versions', [])
    if not transcript_versions:
        raise ValueError("No transcript_versions found in data")
    
    transcript_version = transcript_versions[0]
    transcript = transcript_version.get('transcript', {})
    results = transcript.get('results', {})
    
    # Process each result segment
    for segment_id, segment_data in results.items():
        timestamps = segment_data.get('timestamps', [])
        
        for timestamp in timestamps:
            if len(timestamp) >= 4:
                word = timestamp[0]
                start_time = timestamp[1]
                end_time = timestamp[2]
                confidence = timestamp[3]
                
                word_data = {
                    'word': word,
                    'confidence': confidence,
                    'start_time': start_time,
                    'end_time': end_time,
                    'segment_id': segment_id,
                    'category': get_confidence_category(confidence)
                }
                
                all_words.append(word_data)
    
    # Sort chronologically
    all_words.sort(key=lambda x: x['start_time'])
    
    return all_words


def chunk_phrases(words, time_gap_threshold=2.0):
    """Group words into phrases based on time proximity."""
    if not words:
        return []
    
    phrases = []
    current_phrase = [words[0]]
    
    for i in range(1, len(words)):
        prev_word = words[i-1]
        curr_word = words[i]
        
        gap = curr_word['start_time'] - prev_word['end_time']
        
        if gap <= time_gap_threshold:
            current_phrase.append(curr_word)
        else:
            phrases.append(current_phrase)
            current_phrase = [curr_word]
    
    if current_phrase:
        phrases.append(current_phrase)
    
    return phrases


def find_media_unit_periods(data):
    """Find all media unit periods (ON) and break periods (OFF)."""
    transcript_versions = data.get('transcript_versions', [])
    if not transcript_versions:
        return [], []
    
    transcript_version = transcript_versions[0]
    transcript = transcript_version.get('transcript', {})
    results = transcript.get('results', {})
    
    media_unit_ends = []
    media_unit_begins = []
    
    for segment_id, segment_data in results.items():
        text = segment_data.get('text', '').lower()
        timestamps = segment_data.get('timestamps', [])
        
        if not timestamps:
            continue
            
        start_time = timestamps[0][1]
        
        end_match = re.search(r'(end|ends)\s+(of\s+)?media\s+unit\s+(\d+|one|two|three|four|five)', text)
        if end_match:
            unit_num = end_match.group(3)
            unit_map = {'one': '1', 'two': '2', 'three': '3', 'four': '4', 'five': '5'}
            unit_num = unit_map.get(unit_num, unit_num)
            media_unit_ends.append((start_time, unit_num))
        
        begin_match = re.search(r'beginning\s+(of\s+)?media\s+unit\s+(\d+|one|two|three|four|five)', text)
        if begin_match:
            unit_num = begin_match.group(2)
            unit_map = {'one': '1', 'two': '2', 'three': '3', 'four': '4', 'five': '5'}
            unit_num = unit_map.get(unit_num, unit_num)
            media_unit_begins.append((start_time, unit_num))
    
    media_unit_ends.sort(key=lambda x: x[0])
    media_unit_begins.sort(key=lambda x: x[0])
    
    # Get transcript start time
    all_times = []
    for segment_data in results.values():
        timestamps = segment_data.get('timestamps', [])
        if timestamps:
            all_times.append(timestamps[0][1])
    transcript_start = min(all_times) if all_times else 0
    
    # Build periods
    on_periods = []
    off_periods = []
    
    # First media unit starts at transcript start
    if media_unit_begins:
        first_begin_time = media_unit_begins[0][0]
        if transcript_start < first_begin_time:
            on_periods.append((transcript_start, first_begin_time, '1'))
    
    # Match ends with beginnings
    for end_time, end_unit in media_unit_ends:
        for begin_time, begin_unit in media_unit_begins:
            if begin_time > end_time:
                off_periods.append((end_time, begin_time))
                on_periods.append((begin_time, None, begin_unit))
                break
    
    # Set end times for on periods
    for i in range(len(on_periods)):
        if i < len(on_periods) - 1:
            if i < len(off_periods):
                on_periods[i] = (on_periods[i][0], off_periods[i][0], on_periods[i][2])
        else:
            if len(off_periods) > len(on_periods) - 1:
                on_periods[i] = (on_periods[i][0], off_periods[-1][0], on_periods[i][2])
    
    # Get transcript end time
    all_times = []
    for segment_data in results.values():
        timestamps = segment_data.get('timestamps', [])
        if timestamps:
            all_times.append(timestamps[-1][2])
    transcript_end = max(all_times) if all_times else 0
    
    if on_periods and on_periods[-1][1] is None:
        on_periods[-1] = (on_periods[-1][0], transcript_end, on_periods[-1][2])
    
    return on_periods, off_periods


def is_in_period(time, periods):
    """Check if a time falls within any of the given periods."""
    for period in periods:
        if len(period) == 3:
            start, end, unit_num = period
        else:
            start, end = period
        if start <= time < end:
            return True
    return False


def analyze_confidence_by_period(all_words, on_periods, off_periods):
    """Analyze confidence statistics for ON vs OFF periods."""
    on_words = []
    off_words = []
    
    for word in all_words:
        start_time = word['start_time']
        if is_in_period(start_time, on_periods):
            on_words.append(word)
        elif is_in_period(start_time, off_periods):
            off_words.append(word)
    
    # Calculate statistics for ON period
    on_stats = {'low': 0, 'medium': 0, 'high': 0, 'perfect': 0}
    for word in on_words:
        on_stats[word['category']] += 1
    on_total = len(on_words)
    
    # Calculate statistics for OFF period
    off_stats = {'low': 0, 'medium': 0, 'high': 0, 'perfect': 0}
    for word in off_words:
        off_stats[word['category']] += 1
    off_total = len(off_words)
    
    return {
        'on': {
            'total': on_total,
            'stats': on_stats,
            'percentages': {
                'low': (on_stats['low'] / on_total * 100) if on_total > 0 else 0,
                'medium': (on_stats['medium'] / on_total * 100) if on_total > 0 else 0,
                'high': (on_stats['high'] / on_total * 100) if on_total > 0 else 0,
                'perfect': (on_stats['perfect'] / on_total * 100) if on_total > 0 else 0
            }
        },
        'off': {
            'total': off_total,
            'stats': off_stats,
            'percentages': {
                'low': (off_stats['low'] / off_total * 100) if off_total > 0 else 0,
                'medium': (off_stats['medium'] / off_total * 100) if off_total > 0 else 0,
                'high': (off_stats['high'] / off_total * 100) if off_total > 0 else 0,
                'perfect': (off_stats['perfect'] / off_total * 100) if off_total > 0 else 0
            }
        }
    }


def analyze_file(file_path):
    """Analyze an HTML file and return statistics."""
    with open(file_path, 'r', encoding='utf-8') as f:
        html_content = f.read()
    
    data = extract_json_from_html(html_content)
    all_words = extract_all_words(data)
    
    # Calculate statistics by category
    stats = {
        'perfect': {'count': 0, 'words': []},
        'high': {'count': 0, 'words': []},
        'medium': {'count': 0, 'words': []},
        'low': {'count': 0, 'words': []}
    }
    
    for word in all_words:
        category = word['category']
        stats[category]['count'] += 1
        stats[category]['words'].append(word)
    
    total_words = len(all_words)
    
    # Calculate percentages
    for category in stats:
        count = stats[category]['count']
        stats[category]['percentage'] = (count / total_words * 100) if total_words > 0 else 0
    
    # Time information
    if all_words:
        start_time = all_words[0]['start_time']
        end_time = all_words[-1]['end_time']
        duration = end_time - start_time
    else:
        start_time = end_time = duration = 0
    
    # Chunk phrases for highlighted words (low, medium, high - not perfect)
    highlighted_words = [w for w in all_words if w['category'] != 'perfect']
    highlighted_phrases = chunk_phrases(highlighted_words, time_gap_threshold=2.0)
    
    # Analyze on/off record periods
    on_periods, off_periods = find_media_unit_periods(data)
    
    # If no media units found, treat entire transcript as one media unit
    if not on_periods and not off_periods:
        # Entire file is one media unit, no breaks
        media_units_count = 1
        breaks_count = 0
        # Create one period covering entire transcript
        if all_words:
            transcript_start = all_words[0]['start_time']
            transcript_end = all_words[-1]['end_time']
            on_periods = [(transcript_start, transcript_end, '1')]
            off_periods = []
            # Analyze confidence for the single period
            on_off_stats = analyze_confidence_by_period(all_words, on_periods, off_periods)
        else:
            on_off_stats = None
    else:
        media_units_count = len(on_periods) if on_periods else 1  # Default to 1 if somehow empty
        breaks_count = len(off_periods) if off_periods else 0
        on_off_stats = analyze_confidence_by_period(all_words, on_periods, off_periods)
    
    return {
        'total_words': total_words,
        'stats': stats,
        'start_time': start_time,
        'end_time': end_time,
        'duration': duration,
        'highlighted_phrases': highlighted_phrases,
        'all_words': all_words,
        'media_units_count': media_units_count,
        'breaks_count': breaks_count,
        'on_off_stats': on_off_stats
    }


@app.route('/')
def index():
    """Render the main page."""
    return render_template('index.html')


@app.route('/upload', methods=['POST'])
def upload_file():
    """Handle file upload and return analysis results."""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file type. Only HTML files are allowed.'}), 400
    
    try:
        # Get original filename and extract just the name (no path)
        original_filename = file.filename
        if not original_filename:
            return jsonify({'error': 'No filename provided'}), 400
        
        # Extract just the filename from path (handles both / and \)
        filename = os.path.basename(original_filename)
        
        # Use secure_filename for the actual file save, but keep original for display
        safe_filename = secure_filename(filename)
        
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], safe_filename)
        file.save(file_path)
        
        # Analyze the file
        results = analyze_file(file_path)
        
        # Format results for JSON response - use just the filename, not full path
        formatted_results = {
            'filename': filename,
            'total_words': results['total_words'],
            'stats': {},
            'time_info': {
                'start': format_time(results['start_time']),
                'end': format_time(results['end_time']),
                'duration': format_time(results['duration'])
            },
            'phrases': [],
            'media_units_count': results.get('media_units_count', 1),  # Default to 1 if not found
            'breaks_count': results.get('breaks_count', 0),
            'on_off_stats': results.get('on_off_stats')
        }
        
        # Format stats
        for category in ['low', 'medium', 'high', 'perfect']:
            stats = results['stats'][category]
            formatted_results['stats'][category] = {
                'count': stats['count'],
                'percentage': round(stats['percentage'], 2)
            }
        
        # Format on/off record stats if available
        if results.get('on_off_stats'):
            formatted_results['on_off_stats'] = {
                'on': {
                    'total': results['on_off_stats']['on']['total'],
                    'counts': {
                        'low': results['on_off_stats']['on']['stats']['low'],
                        'medium': results['on_off_stats']['on']['stats']['medium'],
                        'high': results['on_off_stats']['on']['stats']['high'],
                        'perfect': results['on_off_stats']['on']['stats']['perfect']
                    },
                    'percentages': {
                        'low': round(results['on_off_stats']['on']['percentages']['low'], 2),
                        'medium': round(results['on_off_stats']['on']['percentages']['medium'], 2),
                        'high': round(results['on_off_stats']['on']['percentages']['high'], 2),
                        'perfect': round(results['on_off_stats']['on']['percentages']['perfect'], 2)
                    }
                },
                'off': {
                    'total': results['on_off_stats']['off']['total'],
                    'counts': {
                        'low': results['on_off_stats']['off']['stats']['low'],
                        'medium': results['on_off_stats']['off']['stats']['medium'],
                        'high': results['on_off_stats']['off']['stats']['high'],
                        'perfect': results['on_off_stats']['off']['stats']['perfect']
                    },
                    'percentages': {
                        'low': round(results['on_off_stats']['off']['percentages']['low'], 2),
                        'medium': round(results['on_off_stats']['off']['percentages']['medium'], 2),
                        'high': round(results['on_off_stats']['off']['percentages']['high'], 2),
                        'perfect': round(results['on_off_stats']['off']['percentages']['perfect'], 2)
                    }
                }
            }
        
        # Format phrases (limit to first 100 for performance)
        for phrase in results['highlighted_phrases'][:100]:
            phrase_data = {
                'start_time': format_time(phrase[0]['start_time']),
                'end_time': format_time(phrase[-1]['end_time']),
                'text': ' '.join([w['word'] for w in phrase]),
                'words': len(phrase),
                'avg_confidence': round(sum(w['confidence'] for w in phrase) / len(phrase), 3),
                'category': phrase[0]['category'],
                'words_detail': [
                    {
                        'word': w['word'],
                        'confidence': w['confidence'],
                        'category': w['category']
                    }
                    for w in phrase
                ]
            }
            formatted_results['phrases'].append(phrase_data)
        
        # Clean up uploaded file
        try:
            os.remove(file_path)
        except:
            pass
        
        return jsonify(formatted_results)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    # For local development
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_ENV') == 'development'
    print(f"Starting Flask server on http://127.0.0.1:{port}")
    print("Press Ctrl+C to stop")
    app.run(debug=debug, host='0.0.0.0', port=port, use_reloader=False)

