/**
 * Mood-Based Music Generator - Frontend
 * Webcam capture, emotion detection API, Spotify recommendations
 */

// DOM elements
const webcam = document.getElementById("webcam");
const canvas = document.getElementById("capture-canvas");
const btnStart = document.getElementById("btn-start");
const btnDetect = document.getElementById("btn-detect");
const btnSongs = document.getElementById("btn-songs");
const cameraStatus = document.getElementById("camera-status");
const loadingBox = document.getElementById("loading");
const moodResult = document.getElementById("mood-result");
const errorBox = document.getElementById("error-box");
const songsLoading = document.getElementById("songs-loading");
const songsContainer = document.getElementById("songs-container");

// Store current detected mood
let currentMood = null;
let mediaStream = null;

// Emoji map for moods
const MOOD_EMOJIS = {
    happy: "😊",
    sad: "😢",
    angry: "😠",
    neutral: "😐",
    surprise: "😲",
    surprised: "😲",
    fear: "😨",
    disgust: "🤢",
};

/**
 * Start webcam using browser getUserMedia API
 */
async function startCamera() {
    try {
        hideError();

        if (mediaStream) {
            mediaStream.getTracks().forEach((track) => track.stop());
        }

        mediaStream = await navigator.mediaDevices.getUserMedia({
            video: { facingMode: "user", width: 640, height: 480 },
            audio: false,
        });

        webcam.srcObject = mediaStream;
        await webcam.play();

        btnDetect.disabled = false;
        cameraStatus.textContent = "Camera is active. Click 'Detect Mood' when ready.";
        cameraStatus.style.color = "#00d4aa";
    } catch (err) {
        showError("Camera access denied or not available. Please allow webcam permission.");
        cameraStatus.textContent = "Could not start camera.";
        console.error(err);
    }
}

/**
 * Capture current video frame as base64 JPEG
 */
function captureFrame() {
    const context = canvas.getContext("2d");
    canvas.width = webcam.videoWidth;
    canvas.height = webcam.videoHeight;
    context.drawImage(webcam, 0, 0, canvas.width, canvas.height);
    return canvas.toDataURL("image/jpeg", 0.85);
}

/**
 * Send image to Flask /detect-emotion endpoint
 */
async function detectMood() {
    if (!mediaStream) {
        showError("Please start the camera first.");
        return;
    }

    hideError();
    showLoading(true);
    btnDetect.disabled = true;
    currentMood = null;
    btnSongs.disabled = true;

    try {
        const imageBase64 = captureFrame();

        const response = await fetch("/detect-emotion", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ image: imageBase64 }),
        });

        const data = await response.json();

        if (!data.success) {
            showMoodPlaceholder();
            showError(data.error || "Could not detect mood.");
            return;
        }

        currentMood = data.mood;
        displayMood(data.mood_label, data.confidence, data.mood);
        btnSongs.disabled = false;
    } catch (err) {
        showError("Network error while detecting mood.");
        console.error(err);
    } finally {
        showLoading(false);
        btnDetect.disabled = false;
    }
}

/**
 * Fetch Spotify recommendations for detected mood
 */
async function getSongs() {
    if (!currentMood) {
        showError("Please detect your mood first.");
        return;
    }

    hideError();
    songsLoading.classList.remove("hidden");
    btnSongs.disabled = true;
    songsContainer.innerHTML = "";

    try {
        const response = await fetch(`/recommend-music/${currentMood}`);
        const data = await response.json();

        if (!data.success) {
            songsContainer.innerHTML =
                '<p class="empty-text">Could not load songs. Check Spotify API keys in .env</p>';
            showError(data.error || "Failed to fetch songs.");
            return;
        }

        displaySongs(data.songs);
    } catch (err) {
        showError("Network error while fetching songs.");
        console.error(err);
    } finally {
        songsLoading.classList.add("hidden");
        btnSongs.disabled = false;
    }
}

/**
 * Show detected mood on screen
 */
function displayMood(label, confidence, moodKey) {
    const emoji = MOOD_EMOJIS[moodKey] || "🎭";

    moodResult.innerHTML = `
        <div class="mood-display">
            <span class="mood-emoji">${emoji}</span>
            <p class="mood-label">${label}</p>
            <p class="confidence">Confidence: ${confidence}%</p>
        </div>
    `;
}

function showMoodPlaceholder() {
    moodResult.innerHTML = `
        <div class="mood-placeholder">
            <span class="emoji">🎭</span>
            <p>Your mood will appear here after detection.</p>
        </div>
    `;
}

/**
 * Render song cards from API response
 */
function displaySongs(songs) {
    if (!songs || songs.length === 0) {
        songsContainer.innerHTML = '<p class="empty-text">No songs found for this mood.</p>';
        return;
    }

    songsContainer.innerHTML = songs
        .map(
            (song) => `
        <article class="song-card">
            <img src="${song.image || "https://via.placeholder.com/300?text=No+Cover"}"
                 alt="${song.name} album cover"
                 onerror="this.src='https://via.placeholder.com/300?text=No+Cover'">
            <div class="song-info">
                <h3 title="${song.name}">${song.name}</h3>
                <p>${song.artist}</p>
                <a href="${song.spotify_url}" target="_blank" rel="noopener noreferrer">
                    Open in Spotify
                </a>
            </div>
        </article>
    `
        )
        .join("");
}

function showLoading(show) {
    loadingBox.classList.toggle("hidden", !show);
    if (show) {
        moodResult.classList.add("hidden");
    } else {
        moodResult.classList.remove("hidden");
    }
}

function showError(message) {
    errorBox.textContent = message;
    errorBox.classList.remove("hidden");
}

function hideError() {
    errorBox.classList.add("hidden");
    errorBox.textContent = "";
}

// Button event listeners
btnStart.addEventListener("click", startCamera);
btnDetect.addEventListener("click", detectMood);
btnSongs.addEventListener("click", getSongs);
