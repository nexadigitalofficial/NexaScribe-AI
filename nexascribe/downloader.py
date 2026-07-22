import os
import re
import yt_dlp
from youtube_transcript_api.formatters import TextFormatter
from .proxies import ProxyPoolManager

def sanitize_filename(name):
    return re.sub(r'[\\/*?:"<>|]', "", name)

class NexaScribeEngine:
    def __init__(self, channel_url, output_dir="output_transcripts", languages=None):
        self.channel_url = channel_url
        self.output_dir = output_dir
        self.languages = languages or ['tr', 'en']
        self.formatter = TextFormatter()
        self.proxy_manager = ProxyPoolManager()

        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)

    def fetch_channel_videos(self):
        print(f"[NexaScribe] Fetching video catalog for: {self.channel_url}")
        cmd = ["yt-dlp", "--flat-playlist", "--print", "%(id)s|%(title)s", f"{self.channel_url.rstrip('/')}/videos"]
        import subprocess
        res = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='ignore')
        
        videos = []
        for line in res.stdout.splitlines():
            line = line.strip()
            if '|' in line:
                vid, title = line.split('|', 1)
                videos.append((vid, title))
                
        print(f"[NexaScribe] Found {len(videos)} videos in channel.")
        return videos

    def process_all(self):
        videos = self.fetch_channel_videos()
        if not videos:
            print("[NexaScribe] No videos found. Exiting.")
            return

        remaining = []
        for vid, title in videos:
            safe_title = sanitize_filename(title)
            filename = os.path.join(self.output_dir, f"{safe_title}.txt")
            if not os.path.exists(filename):
                remaining.append((vid, title, filename))

        print(f"[NexaScribe] Total videos to download: {len(remaining)} (Skipped {len(videos) - len(remaining)} existing)")
        if not remaining:
            print("[NexaScribe] All transcripts are already present in output directory.")
            return

        proxies = self.proxy_manager.refresh_pool(target_count=25)
        if not proxies:
            print("[NexaScribe] Failed to obtain working proxies. Exiting.")
            return

        idx = 0
        for vid, title, filename in remaining:
            success = False
            attempts = 0
            while not success and attempts < len(proxies) * 2:
                attempts += 1
                proxy, session, ytt = proxies[idx % len(proxies)]
                idx += 1

                try:
                    transcript = ytt.list(vid).find_transcript(self.languages).fetch()
                    formatted_text = self.formatter.format_transcript(transcript)
                    
                    with open(filename, 'w', encoding='utf-8') as f:
                        f.write(formatted_text)
                    print(f"  [✔ SUCCESS] Saved: {os.path.basename(filename)}")
                    success = True
                except Exception as e:
                    pass

            if not success:
                print(f"  [✘ FAILED] Could not fetch transcript for video ID: {vid}")
