# NexaScribe-AI ⚡
> **High-Performance, Anti-Block YouTube Channel Transcript Extractor with Parallel Proxy Rotation**

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

NexaScribe-AI is an enterprise-grade automated pipeline designed to extract, clean, and format transcripts for **all videos in any YouTube channel**. It solves YouTube's aggressive rate-limiting (`429 Too Many Requests` & `IpBlocked` errors) by implementing a multi-threaded parallel proxy harvester and rotation engine.

---

## ✨ Features

- 🚀 **Bypass YouTube IP Blocks**: Integrated real-time multi-threaded proxy scraper and verifier that continuously rotates active proxies.
- ⚡ **Multi-Threaded Proxy Verification**: Tests up to 50 proxies concurrently in seconds.
- 🎯 **Automatic Channel Scraping**: Automatically enumerates all videos in any YouTube channel URL or handle (`@ChannelName`).
- 🧹 **Clean Formatting**: Formats captions into clean `.txt` files without timestamp clutter or duplicate captions.
- 🔄 **Incremental Resume**: Skips videos that have already been downloaded, allowing seamless execution across multiple runs.
- 🌐 **Multi-Language Priority**: Customizable caption language fallback order (e.g. `tr`, `en`).

---

## 🛠️ Installation

```bash
# Clone the repository
git clone https://github.com/nexadigitalofficial/NexaScribe-AI.git
cd NexaScribe-AI

# Install dependencies
pip install -r requirements.txt
```

---

## 🚀 Quick Start

### Basic Usage
To scrape transcripts for a YouTube channel:

```bash
python main.py https://www.youtube.com/@AdashPodcast
```

### Custom Output Directory & Languages

```bash
python main.py https://www.youtube.com/@AdashPodcast -o my_transcripts -l tr en
```

---

## 📂 Project Architecture

```
NexaScribe-AI/
├── nexascribe/
│   ├── __init__.py        # Package initialization
│   ├── proxies.py         # Multi-threaded proxy scraper & verifier
│   └── downloader.py      # Channel catalog fetcher & transcript engine
├── main.py                # Command Line Interface (CLI)
├── requirements.txt       # Dependencies
├── .gitignore             # Git exclusion rules
├── LICENSE                # MIT License
└── README.md              # Project documentation
```

---

## 🛡️ License

Distributed under the MIT License. See `LICENSE` for more information.
