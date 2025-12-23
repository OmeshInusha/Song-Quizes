import requests
from bs4 import BeautifulSoup
import re
import xml.etree.ElementTree as ET
import sqlite3

# --- Setup SQLite3 database ---
conn = sqlite3.connect("lyrics.db")
cursor = conn.cursor()

# Create table if it doesn't exist
cursor.execute("""
CREATE TABLE IF NOT EXISTS songs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT,
    lyric TEXT,
    artist TEXT,
    link TEXT
)
""")
conn.commit()

# --- Fetch sitemap ---
sitemap = "https://lyrics-lk.com/sitemap.xml"
response = requests.get(sitemap)
root = ET.fromstring(response.content)

# --- Iterate over <url> elements ---
count = 0
for url in root.findall("{http://www.sitemaps.org/schemas/sitemap/0.9}url"):
    loc = url.find("{http://www.sitemaps.org/schemas/sitemap/0.9}loc").text
    if "/song/" in loc:
        count += 1
        print(count)
        if count < 7724:
            continue
        page_response = requests.get(loc)
        soup = BeautifulSoup(page_response.content, "html.parser")
        try:
            titles = soup.find_all(
                "h2",
                attrs={"class":"text-xl font-bold mb-3 flex items-center text-gray-900 dark:text-white"}
            )
            lyrics = soup.find_all(
                "pre",
                attrs={"class":"whitespace-pre-wrap font-mono text-base leading-relaxed bg-gray-50 dark:bg-gray-900 p-4 rounded-lg text-gray-800 dark:text-gray-200 overflow-x-auto font-sinhala"}
            )


            # Make sure we have the elements
            if len(titles) < 2 or len(lyrics) < 1:
                continue

            title = titles[1].text.strip()
            lyric = lyrics[0].text.strip()

            # Extract artist from URL
            match = re.search(r'/song/([^/]+)/', loc)
            if match:
                artist_slug = match.group(1)
                artist_name = artist_slug.replace('-', ' ').title()
            else:
                artist_name = "Unknown"
            try:
                video_link  =  soup.find("img", attrs={"class":"absolute top-0 left-0 w-full h-full object-cover"}).get("src")
                video_id = re.search(r"/vi/([a-zA-Z0-9_-]+)/", video_link).group(1)
                youtube_link = f"https://www.youtube.com/watch?v={video_id}"
                # --- Insert into SQLite3 ---
            except AttributeError:
                youtube_link = None
            cursor.execute("""
            INSERT INTO songs (title, lyric, artist , link ) VALUES (?, ?, ? , ?)
            """, (title, lyric, artist_name , youtube_link))
            conn.commit()
            print(f"Inserted: {title} by {artist_name}")

        except Exception as e:
            print(f"Error processing {loc}: {e}")
            continue

# Close database connection
conn.close()
print("Done!")
