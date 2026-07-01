"""
Mood-Based Music Generator (From Face)
Flask backend: emotion detection + Spotify music recommendations.
"""

import base64
import os
import re
import sqlite3
from datetime import datetime
import cv2
import numpy as np
import requests
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__)

# Optional dependency (FER depends on TensorFlow, which may not exist for newer Python versions)
FER_AVAILABLE = True
FER_IMPORT_ERROR = ""
try:
    # Newer fer versions keep the class in fer/fer.py
    from fer.fer import FER  # type: ignore
except Exception as exc:
    FER_AVAILABLE = False
    FER_IMPORT_ERROR = str(exc)

# Folder paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "database", "mood_history.db")
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")

# Spotify credentials from .env
SPOTIFY_CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID", "")
SPOTIFY_CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET", "")

# Mood -> Spotify search keywords (simple mapping for recommendations)
MOOD_SEARCH_QUERIES = {
    "happy": "happy upbeat pop",
    "sad": "sad emotional ballad",
    "angry": "angry rock intense",
    "neutral": "chill relaxing ambient",
    "surprised": "energetic dance surprise",
    "fear": "dark cinematic tension",
    "disgust": "alternative experimental",
}

# FER emotion names -> display mood labels
EMOTION_LABELS = {
    "happy": "Happy",
    "sad": "Sad",
    "angry": "Angry",
    "neutral": "Neutral",
    "surprise": "Surprised",
    "fear": "Fearful",
    "disgust": "Disgusted",
}

# Create emotion detector once (loads model at startup)
emotion_detector = FER(mtcnn=False) if FER_AVAILABLE else None


def init_database():
    """Create SQLite table for mood history if it does not exist."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS mood_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            mood TEXT NOT NULL,
            confidence REAL,
            created_at TEXT NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()


def save_mood_history(mood, confidence):
    """Save detected mood to database (optional feature)."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO mood_history (mood, confidence, created_at) VALUES (?, ?, ?)",
        (mood, confidence, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
    )
    conn.commit()
    conn.close()


def decode_base64_image(image_data):
    """
    Convert base64 webcam frame to OpenCV image (numpy array).
    Accepts: data:image/png;base64,xxxx  OR  raw base64 string
    """
    if "," in image_data:
        image_data = image_data.split(",", 1)[1]

    image_bytes = base64.b64decode(image_data)
    image_array = np.frombuffer(image_bytes, dtype=np.uint8)
    image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)
    return image


def detect_emotion_from_image(image):
    """
    Detect dominant emotion using FER library.
    Returns: (mood_key, confidence, all_scores) or (None, 0, {}) if no face.
    """
    if not FER_AVAILABLE or emotion_detector is None:
        return None, 0, {"error": "FER not installed"}

    if image is None:
        return None, 0, {}

    # FER expects RGB; OpenCV loads BGR
    rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    results = emotion_detector.detect_emotions(rgb_image)

    if not results:
        return None, 0, {}

    # Use first detected face (webcam usually has one face)
    emotions = results[0]["emotions"]
    dominant_mood = max(emotions, key=emotions.get)
    confidence = round(emotions[dominant_mood] * 100, 2)
    return dominant_mood, confidence, emotions


def get_spotify_access_token():
    """Get Spotify API token using Client Credentials flow."""
    if not SPOTIFY_CLIENT_ID or not SPOTIFY_CLIENT_SECRET:
        return None

    auth_string = f"{SPOTIFY_CLIENT_ID}:{SPOTIFY_CLIENT_SECRET}"
    auth_bytes = auth_string.encode("utf-8")
    auth_base64 = base64.b64encode(auth_bytes).decode("utf-8")

    url = "https://accounts.spotify.com/api/token"
    headers = {
        "Authorization": f"Basic {auth_base64}",
        "Content-Type": "application/x-www-form-urlencoded",
    }
    data = {"grant_type": "client_credentials"}

    response = requests.post(url, headers=headers, data=data, timeout=10)
    if response.status_code != 200:
        return None

    return response.json().get("access_token")


def fetch_spotify_tracks(mood):
    """Search Spotify tracks based on detected mood."""
    token = get_spotify_access_token()
    if not token:
        return {
            "error": "Spotify credentials missing or invalid. Check your .env file."
        }

    mood_key = mood.lower()
    # Map 'surprised' display name back to 'surprise' for search
    if mood_key == "surprised":
        mood_key = "surprise"

    search_query = MOOD_SEARCH_QUERIES.get(mood_key, "popular hits")
    search_url = "https://api.spotify.com/v1/search"
    headers = {"Authorization": f"Bearer {token}"}
    params = {"q": search_query, "type": "track", "limit": 8}

    response = requests.get(search_url, headers=headers, params=params, timeout=10)
    if response.status_code != 200:
        # Print details to server console for easier debugging during development
        try:
            print("Spotify error:", response.status_code, response.text)
        except Exception:
            pass
        return {
            "error": f"Failed to fetch songs from Spotify (status {response.status_code})."
        }

    items = response.json().get("tracks", {}).get("items", [])
    songs = []

    for track in items:
        artists = ", ".join(artist["name"] for artist in track.get("artists", []))
        album = track.get("album", {})
        images = album.get("images", [])
        image_url = images[0]["url"] if images else ""

        songs.append(
            {
                "name": track.get("name", "Unknown"),
                "artist": artists or "Unknown Artist",
                "album": album.get("name", "Unknown Album"),
                "image": image_url,
                "spotify_url": track.get("external_urls", {}).get("spotify", ""),
            }
        )

    return {"mood": mood, "songs": songs}


@app.route("/")
def home():
    """Render main page."""
    return render_template("index.html")


@app.route("/detect-emotion", methods=["POST"])
def detect_emotion():
    """
    Accept webcam image (base64 JSON) and return detected mood.
    JSON body: { "image": "data:image/jpeg;base64,..." }
    """
    try:
        if not FER_AVAILABLE:
            return jsonify(
                {
                    "success": False,
                    "error": (
                        "Emotion detection dependencies are not installed for this Python version. "
                        "Install Python 3.10–3.12 (recommended 3.11), create a new venv, then run "
                        "`pip install -r requirements.txt`. "
                        f"Import error: {FER_IMPORT_ERROR}"
                    ),
                }
            ), 500

        data = request.get_json(silent=True) or {}
        image_data = data.get("image", "")

        if not image_data:
            return jsonify({"success": False, "error": "No image received."}), 400

        image = decode_base64_image(image_data)
        if image is None:
            return jsonify({"success": False, "error": "Invalid image data."}), 400

        mood_key, confidence, all_emotions = detect_emotion_from_image(image)

        if mood_key is None:
            return jsonify(
                {
                    "success": False,
                    "error": "No face detected. Please face the camera clearly.",
                }
            ), 200

        # Save optional history
        save_mood_history(mood_key, confidence)

        mood_label = EMOTION_LABELS.get(mood_key, mood_key.capitalize())

        return jsonify(
            {
                "success": True,
                "mood": mood_key,
                "mood_label": mood_label,
                "confidence": confidence,
                "emotions": all_emotions,
            }
        )

    except Exception as exc:
        return jsonify({"success": False, "error": f"Detection failed: {str(exc)}"}), 500


@app.route("/recommend-music/<mood>", methods=["GET"])
def recommend_music(mood):
    """Return Spotify song recommendations for a given mood."""
    try:
        # Allow only safe mood names in URL
        if not re.match(r"^[a-zA-Z]+$", mood):
            return jsonify({"error": "Invalid mood."}), 400

        result = fetch_spotify_tracks(mood)
        if "error" in result:
            return jsonify({"success": False, **result}), 400

        return jsonify({"success": True, **result})

    except Exception as exc:
        return jsonify({"success": False, "error": str(exc)}), 500


# Setup folders and database (works for both `python app.py` and gunicorn)
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
init_database()


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    debug = os.getenv("FLASK_DEBUG", "true").lower() == "true"
    print("Starting Mood-Based Music Generator...")
    print(f"Open http://127.0.0.1:{port} in your browser")
    app.run(debug=debug, host="0.0.0.0", port=port)
