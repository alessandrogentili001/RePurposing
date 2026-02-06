import os
import sys

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.ingestion import download_post

TARGET_URLS = [
    "https://www.instagram.com/p/DS24RJGDM0J/?img_index=10",
    "https://www.instagram.com/p/DTTIDo1DKoM/?img_index=3",
    "https://www.instagram.com/p/DTK4ZScDDby/?img_index=3",
    "https://www.instagram.com/p/DTIFVuGDPVX/?img_index=2"
]

DOWNLOADS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "downloads")

print(f"🚀 Downloading {len(TARGET_URLS)} Test Posts to: {DOWNLOADS_DIR}")

for url in TARGET_URLS:
    try:
        print(f"Downloading: {url}")
        download_post(url, DOWNLOADS_DIR)
    except Exception as e:
        print(f"❌ Failed {url}: {e}")

print("✅ Download Complete.")
