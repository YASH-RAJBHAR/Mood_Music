# Deploy Mood Music Generator

This guide deploys the Flask app to **Render** (beginner-friendly).  
Your app uses **TensorFlow + FER**, so it needs **at least 1–2 GB RAM** (free tier will fail).

---

## Before you deploy

1. Push project to **GitHub** (do not commit `.env`).
2. Have Spotify **Client ID** and **Client Secret** ready.
3. Spotify developer account should have **Premium** (otherwise songs return 403).

---

## Step 1: Push to GitHub

```powershell
cd D:\Projects\MoodMusicAI
git init
git add .
git commit -m "Mood Music Generator project"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/mood-music-ai.git
git push -u origin main
```

---

## Step 2: Deploy on Render

1. Go to [https://render.com](https://render.com) and sign up (GitHub login is easiest).
2. Click **New +** → **Web Service**.
3. Connect your GitHub repo `mood-music-ai`.
4. Settings:
   - **Name:** `mood-music-generator`
   - **Runtime:** Python 3
   - **Build Command:** `pip install --upgrade pip && pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app --bind 0.0.0.0:$PORT --timeout 120 --workers 1`
   - **Plan:** **Starter** (recommended) — Free tier is too small for ML libraries

5. Add **Environment Variables**:
   - `SPOTIFY_CLIENT_ID` = your client id
   - `SPOTIFY_CLIENT_SECRET` = your client secret
   - `FLASK_DEBUG` = `false`

6. Click **Create Web Service** and wait (first build may take 10–15 minutes).

Your live URL will look like:
`https://mood-music-generator.onrender.com`

---

## Step 3: Update Spotify Dashboard

In [Spotify Developer Dashboard](https://developer.spotify.com/dashboard):

1. Open your app → **Settings**.
2. Add Redirect URI (for form requirement):
   ```text
   https://your-app-name.onrender.com/callback
   ```
3. Click **Save**.

---

## Step 4: Test deployed app

1. Open your Render URL in Chrome.
2. Allow **camera** permission (HTTPS is required for webcam on live sites).
3. Click **Start Camera → Detect Mood → Get Songs**.

---

## Important notes for MCA viva

| Topic | Explanation |
|-------|-------------|
| Why HTTPS? | Browser webcam (`getUserMedia`) works on localhost without HTTPS, but needs HTTPS on deployed sites. |
| Why paid plan? | TensorFlow + FER models need more RAM than free hosting provides. |
| Spotify 403 | Developer account must be Premium for search API in dev mode. |
| Client Credentials | Backend gets token using Client ID + Secret; no user login redirect needed. |

---

## Alternative: Demo on laptop only

If you cannot pay for cloud hosting, run locally for demo:

```powershell
cd D:\Projects\MoodMusicAI
.\venv\Scripts\Activate.ps1
python app.py
```

Open `http://127.0.0.1:5000` during presentation.

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| Build runs out of memory | Upgrade to Starter plan or higher |
| Camera not working | Use HTTPS URL and allow browser permission |
| Songs not loading | Check env vars on Render + Spotify Premium |
| App sleeps on free tier | Upgrade plan or use local demo |
