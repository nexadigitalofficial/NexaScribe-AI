import sys
import argparse
from nexascribe.downloader import NexaScribeEngine

def main():
    if sys.platform == 'win32':
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')

    parser = argparse.ArgumentParser(
        description="NexaScribe-AI: High-Performance Anti-Block YouTube Channel Transcript Scraper"
    )
    parser.add_argument(
        "channel_url",
        nargs="?",
        default="https://www.youtube.com/@AdashPodcast",
        help="YouTube Channel URL (e.g. https://www.youtube.com/@AdashPodcast)"
    )
    parser.add_argument(
        "-o", "--output",
        default="output_transcripts",
        help="Directory to save output .txt files (default: output_transcripts)"
    )
    parser.add_argument(
        "-l", "--languages",
        nargs="+",
        default=["tr", "en"],
        help="Language priority list (default: tr en)"
    )

    args = parser.parse_args()

    print("==========================================================")
    print("           NexaScribe-AI Transcript Engine               ")
    print("==========================================================")
    print(f"Target Channel : {args.channel_url}")
    print(f"Output Directory: {args.output}")
    print(f"Languages      : {args.languages}")
    print("----------------------------------------------------------")

    engine = NexaScribeEngine(
        channel_url=args.channel_url,
        output_dir=args.output,
        languages=args.languages
    )
    engine.process_all()

if __name__ == "__main__":
    main()
