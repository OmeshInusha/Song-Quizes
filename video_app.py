import sqlite3
import random
import re
import requests
import datetime
from flask import Flask, jsonify, send_file, request

app = Flask(__name__)

# Cache for bad video IDs to avoid re-checking
bad_video_cache = set()

def get_db_connection():
    conn = sqlite3.connect('lyrics.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS leaderboard (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            score INTEGER NOT NULL,
            mode TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

# Initialize DB on start
init_db()

def extract_video_id(url):
    if not url:
        return None
    match = re.search(r'v=([a-zA-Z0-9_-]+)', url)
    if match:
        return match.group(1)
    match = re.search(r'/vi/([a-zA-Z0-9_-]+)/', url)
    if match:
        return match.group(1)
    return None

def is_video_playable(video_id):
    if not video_id:
        return False
    if video_id in bad_video_cache:
        return False

    try:
        url = f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={video_id}&format=json"
        response = requests.get(url, timeout=2) 
        if response.status_code == 200:
            return True
        else:
            print(f"Video {video_id} unavailable (Status: {response.status_code})")
            bad_video_cache.add(video_id)
            return False
    except Exception as e:
        print(f"Error checking video {video_id}: {e}")
        return False

def get_lyric_snippet(full_lyric):
    if not full_lyric:
        return "No lyrics available..."
    
    lines = [line.strip() for line in full_lyric.split('\n') if line.strip()]
    if len(lines) <= 4:
        return "<br>".join(lines)
    
    start_idx = random.randint(0, len(lines) - 4)
    snippet = lines[start_idx:start_idx+4]
    return "<br>".join(snippet)

@app.route('/')
def index():
    return send_file('songs.html')

@app.route('/api/question')
def get_question():
    conn = get_db_connection()
    
    attempts = 0
    max_attempts = 15
    correct_song = None
    video_id = None

    while attempts < max_attempts:
        candidate = conn.execute('SELECT * FROM songs WHERE link IS NOT NULL ORDER BY RANDOM() LIMIT 1').fetchone()
        if not candidate:
            break
            
        vid = extract_video_id(candidate['link'])
        
        if vid and vid not in bad_video_cache:
             if is_video_playable(vid):
                correct_song = candidate
                video_id = vid
                break
        
        attempts += 1
    
    if not correct_song:
         correct_song = conn.execute('SELECT * FROM songs WHERE link IS NOT NULL ORDER BY RANDOM() LIMIT 1').fetchone()
         video_id = extract_video_id(correct_song['link'])

    if not correct_song:
        conn.close()
        return jsonify({"error": "No songs found"}), 404

    wrong_songs = conn.execute('SELECT * FROM songs WHERE id != ? ORDER BY RANDOM() LIMIT 3', (correct_song['id'],)).fetchall()
    conn.close()

    options = []
    options.append({
        "text": correct_song['title'],
        "artist": correct_song['artist'],
        "correct": True
    })
    
    for song in wrong_songs:
        options.append({
            "text": song['title'],
            "artist": song['artist'],
            "correct": False
        })
    
    random.shuffle(options)
    lyric_snippet = get_lyric_snippet(correct_song['lyric'])
    
    return jsonify({
        "lyric": lyric_snippet,
        "options": options,
        "videoId": video_id
    })

@app.route('/api/leaderboard', methods=['GET'])
def get_leaderboard():
    mode = request.args.get('mode', 'classic')
    conn = get_db_connection()
    scores = conn.execute('SELECT name, score, timestamp FROM leaderboard WHERE mode = ? ORDER BY score DESC LIMIT 10', (mode,)).fetchall()
    conn.close()
    return jsonify([dict(row) for row in scores])

@app.route('/api/leaderboard', methods=['POST'])
def save_score():
    data = request.json
    name = data.get('name')
    score = data.get('score')
    mode = data.get('mode')
    
    if not name or score is None or not mode:
        return jsonify({"error": "Missing data"}), 400
        
    conn = get_db_connection()
    conn.execute('INSERT INTO leaderboard (name, score, mode) VALUES (?, ?, ?)', (name, score, mode))
    conn.commit()
    conn.close()
    return jsonify({"success": True})

@app.route('/api/search')
def search_songs():
    query = request.args.get('q', '').strip()
    if not query:
        return jsonify([])
    
    conn = get_db_connection()
    # Search in title, artist, or lyrics
    # Using simple LIKE for now
    search_term = f'%{query}%'
    sql = '''
        SELECT * FROM songs 
        WHERE title LIKE ? OR artist LIKE ? OR lyric LIKE ?
        LIMIT 20
    '''
    rows = conn.execute(sql, (search_term, search_term, search_term)).fetchall()
    conn.close()
    
    results = []
    for row in rows:
        vid = extract_video_id(row['link']) if row['link'] else None
        results.append({
            "id": row['id'],
            "title": row['title'] or "Unknown Title",
            "artist": row['artist'] or "Unknown Artist",
            "lyric": row['lyric'] or "",
            "videoId": vid,
            "link": row['link'] or ""
        })
        
    return jsonify(results)

if __name__ == '__main__':
    app.run(debug=True, port=5000)