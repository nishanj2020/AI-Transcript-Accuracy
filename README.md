# 360 Services: AI Transcript Accuracy Estimator

A professional web application for analyzing Auphonic HTML transcript files with confidence scoring and accuracy estimation.

## Features

- **Confidence Analysis**: Categorizes words into Low, Medium, High, and Perfect confidence levels
- **Accuracy Estimation**: Calculates estimated accuracy based on Perfect + High confidence percentages
- **ON/OFF Record Analysis**: Separates analysis for "on the record" and "off the record" periods
- **Media Unit Detection**: Automatically identifies recording breaks and media units
- **Analysis History**: Side-by-side comparison of multiple transcript files
- **Professional UI**: Clean, modern interface matching 360 Services branding

## Installation

1. Clone this repository
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the application:
   ```bash
   python app.py
   ```
4. Open http://127.0.0.1:5000 in your browser

## Usage

1. Upload an Auphonic HTML transcript file
2. View detailed statistics including:
   - Total words and duration
   - Estimated accuracy (Perfect + High confidence %)
   - Confidence breakdown (Low/Medium/High/Perfect)
   - ON/OFF record analysis
   - Media units and recording breaks
3. Compare multiple files using the analysis history sidebar

## Deployment

See `DEPLOYMENT.md` for instructions on deploying to Render.com, Railway.app, or other platforms.

## Requirements

- Python 3.11+
- Flask 3.0.0
- Werkzeug 3.0.1
- Gunicorn (for production)
