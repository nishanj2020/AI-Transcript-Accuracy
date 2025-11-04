# GitHub Setup Instructions

## Step 1: Create GitHub Repository

1. Go to https://github.com and sign in
2. Click the "+" icon in the top right → "New repository"
3. Repository name: `auphonic-transcript-analyzer` (or any name you prefer)
4. Description: "360 Services: AI Transcript Accuracy Estimator"
5. Make it **Public** or **Private** (your choice)
6. **DO NOT** check "Initialize with README" (we already have files)
7. Click "Create repository"

## Step 2: Push Your Code

After creating the repository, GitHub will show you commands. Use these:

```bash
cd "/Users/narora/Dropbox/Cursor/Auphonic Counter"

# Add your GitHub repo as remote (replace YOUR_USERNAME with your GitHub username)
git remote add origin https://github.com/YOUR_USERNAME/auphonic-transcript-analyzer.git

# Push your code
git branch -M main
git push -u origin main
```

**OR** if you prefer SSH:

```bash
git remote add origin git@github.com:YOUR_USERNAME/auphonic-transcript-analyzer.git
git branch -M main
git push -u origin main
```

## Step 3: Deploy to Render.com (Free)

1. Go to https://render.com and sign up/login
2. Click "New +" → "Web Service"
3. Connect your GitHub account
4. Select your repository: `auphonic-transcript-analyzer`
5. Configure:
   - **Name**: `auphonic-analyzer` (or any name)
   - **Environment**: `Python 3`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app`
   - **Plan**: Free
6. Click "Create Web Service"
7. Wait ~5 minutes for deployment
8. Your app will be live at: `https://auphonic-analyzer.onrender.com` (or your chosen name)

## Step 4: Share Your App

Once deployed, share the Render.com URL with others for feedback!

