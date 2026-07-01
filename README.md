# Mood-Based Music Generator (From Face)

A real-time web application that detects your emotion from a webcam image and recommends Spotify songs based on your mood.

**Tech Stack:** Python Flask, OpenCV, FER (Facial Emotion Recognition), Spotify API, HTML/CSS/JavaScript, SQLite (optional history)

---

## Features

- Webcam face capture in the browser
- Emotion detection: happy, sad, angry, neutral, surprised, and more
- Spotify song recommendations with album art and links
- Modern responsive UI with loading animations
- Error handling when no face is detected
- Optional mood history stored in SQLite

---

## Project Structure

```
MoodMusicAI/
├── app.py                 # Flask backend (main entry point)
├── requirements.txt
├── README.md
├── .env.example
├── templates/
│   └── index.html
├── static/
│   ├── css/style.css
│   ├── js/script.js
│   └── uploads/
└── database/
    └── mood_history.db    # Created automatically on first run
```

---

## Setup Instructions

### 1. Prerequisites

- Python **3.10–3.12** (recommended **3.11**)
- Webcam
- Spotify Developer account (free)

> **Important (your current error):** If you use Python **3.14**, `pip` cannot install **TensorFlow** on Windows yet, so emotion detection libraries like `fer` won’t install. Use Python **3.11** for this project.

### 2. Clone or download project

```bash
cd MoodMusicAI
```

### 3. Create virtual environment (recommended)

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

> **Note:** First install may take several minutes because TensorFlow and FER models are large.

### If you have multiple Python versions (Windows)

If you installed Python 3.11, you can create the venv using the Python launcher:

```bash
py -3.11 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### 5. Configure Spotify API

1. Go to [Spotify Developer Dashboard](https://developer.spotify.com/dashboard)
2. Log in and click **Create App**
3. Copy **Client ID** and **Client Secret**
4. Copy `.env.example` to `.env`:

```bash
copy .env.example .env
```

5. Paste your credentials into `.env`:

```
SPOTIFY_CLIENT_ID=your_actual_client_id
SPOTIFY_CLIENT_SECRET=your_actual_client_secret
```

### 6. Run the application

```bash
python app.py
```

Open in browser: **http://127.0.0.1:5000**

---

## How to Use

1. Click **Start Camera** and allow webcam permission
2. Face the camera clearly
3. Click **Detect Mood** — wait for the loading animation
4. View your detected mood and confidence score
5. Click **Get Songs** to load Spotify recommendations

---

## API Routes

| Route | Method | Description |
|-------|--------|-------------|
| `/` | GET | Home page |
| `/detect-emotion` | POST | Send base64 image JSON, returns mood |
| `/recommend-music/<mood>` | GET | Returns Spotify song list for mood |

**Example POST body for `/detect-emotion`:**

```json
{
  "image": "data:image/jpeg;base64,..."
}
```

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| No face detected | Use good lighting, face the camera, move closer |
| Spotify songs not loading | Check `.env` credentials and internet connection |
| Camera not working | Allow browser webcam permission (HTTPS not required on localhost) |
| TensorFlow install error | Use Python 3.10 or 3.11, upgrade pip: `pip install --upgrade pip` |
| Slow first detection | FER loads AI model on first request — this is normal |

---

## For MCA Project / Interview

**Explain simply:**

1. **Frontend** captures webcam frame using JavaScript `getUserMedia()` and sends it as base64 to Flask.
2. **Backend** decodes the image with OpenCV and passes it to the **FER** library for emotion detection.
3. The dominant emotion (e.g. happy) is sent to the **Spotify Search API** with mood-based keywords.
4. Songs are returned as JSON and displayed as cards on the webpage.
5. Optional **SQLite** stores mood history for demo/analytics.

---

## License

Educational project for MCA coursework.
