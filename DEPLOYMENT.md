# Deployment Guide for Auphonic Counter

This guide will help you deploy the Auphonic Counter web app to Render.com (free tier).

## Option 1: Deploy to Render.com (Recommended - Free)

### Step 1: Create a GitHub Repository

1. Go to https://github.com and create a new repository
2. Initialize git in your project folder:
   ```bash
   cd "/Users/narora/Dropbox/Cursor/Auphonic Counter"
   git init
   git add .
   git commit -m "Initial commit"
   ```
3. Push to GitHub:
   ```bash
   git remote add origin <your-github-repo-url>
   git branch -M main
   git push -u origin main
   ```

### Step 2: Deploy to Render

1. Go to https://render.com and sign up (free)
2. Click "New +" → "Web Service"
3. Connect your GitHub repository
4. Configure the service:
   - **Name**: `auphonic-counter` (or any name you like)
   - **Environment**: `Python 3`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app`
   - **Plan**: Free (or paid if you want)
5. Click "Create Web Service"
6. Render will build and deploy your app
7. Once deployed, you'll get a URL like: `https://auphonic-counter.onrender.com`

### Step 3: Update App for Production (if needed)

The app should work as-is, but you may want to:
- Set `debug=False` in production (already handled)
- Add environment variables if needed
- Configure custom domain (paid feature)

## Option 2: Deploy to Railway.app (Alternative - Free)

1. Go to https://railway.app and sign up
2. Click "New Project" → "Deploy from GitHub repo"
3. Connect your repository
4. Railway will auto-detect Python and deploy
5. You'll get a URL like: `https://auphonic-counter.up.railway.app`

## Option 3: Deploy to Fly.io (Alternative - Free)

1. Install Fly CLI: https://fly.io/docs/getting-started/installing-flyctl/
2. Run: `fly launch`
3. Follow the prompts
4. Deploy: `fly deploy`

## Important Notes

- **File Uploads**: The `uploads/` folder is created automatically. On free tiers, files may be deleted when the service restarts.
- **Storage**: For persistent storage, consider using cloud storage (S3, etc.) or upgrade to a paid plan.
- **Sharing**: Once deployed, share the URL with others for feedback!
- **Updates**: After making changes, push to GitHub and Render will auto-deploy.

## Troubleshooting

- If build fails, check the logs in Render dashboard
- Make sure `requirements.txt` has all dependencies
- Ensure `gunicorn` is in requirements.txt (already added)

