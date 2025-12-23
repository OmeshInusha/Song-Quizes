# Sindu Guess - Sinhala Song Quiz

A web-based quiz game that challenges your knowledge of Sinhala music.

## Features
- **Dynamic Quiz**: Fetches random songs from a SQLite database.
- **Lyric Snippets**: Displays a random 4-line snippet of lyrics.
- **Music Playback**: Plays a random snippet of the song from YouTube while you guess.
- **Beautiful UI**: Glassmorphism design with smooth animations.

## Setup

1.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

2.  **Database**:
    Ensure `lyrics.db` is populated. If not, run the scraper (optional):
    ```bash
    python scrape_songs.py
    ```

3.  **Run the App**:
    ```bash
    python backend.py
    ```

4.  **Play**:
    Open your browser and navigate to `http://127.0.0.1:5000`.

## Technologies
- **Backend**: Flask (Python)
- **Frontend**: HTML, Chromium (via Tailwind CSS CDN)
- **Database**: SQLite
