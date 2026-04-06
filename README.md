# View Booster

A robust, multi-threaded YouTube automation Python script designed to simulate organic human behavior and increase video watch time and views. Built using `undetected_chromedriver` to safely bypass bot detection mechanisms.

## ✨ Features

- **Anti-Detection**: Leverages `undetected_chromedriver` to fly under the radar of automated bot detections.
- **Human-like Interaction**: Simulates scrolling, mouse movements, pausing, random viewing durations, toggling fullscreen, and skipping ads.
- **Multi-Threading**: Run multiple browser instances concurrently for higher volume engagement.
- **Traffic Spoofing**: Optionally sources views via YouTube Search rather than direct links.
- **Proxy Rotation**: Automatically fetches and utilizes proxy lists (from local files or URLs like free proxy repositories).
- **Low-Resource Mode**: Option to disable images and GPU rendering to save CPU and RAM during heavy multi-threading.
- **Auto-Cleanup**: Safely handles crashes and cleans up temporary browser profiles on restart.

## 🛠️ Prerequisites

- **Python 3.8+**
- **Google Chrome** installed on your system.

## 📦 Installation

1. Clone or download this repository.
2. Install the required Python packages:

```bash
pip install -r requirements.txt
```

## ⚙️ Configuration

You can customize the script behavior by editing the `Configuration` section at the top of `main.py`:

```python
# --- Configuration ---
URLS_FILE = "urls.txt"
PROXIES_FILE = "https://github.com/proxifly/free-proxy-list/blob/main/proxies/all/data.txt" # or a local file path
USE_PROXIES = False            # Set to True to rotate proxies per browser
LOW_RESOURCE_MODE = True      # Block images and gpu to save CPU/RAM
TRAFFIC_SOURCE = "direct"     # "direct" or "search" (finds video via YouTube search)
MIN_WATCH_TIME = 60           # minimum watch time in seconds
MAX_WATCH_TIME = 180          # maximum watch time in seconds
HEADLESS = False              # Visible browser is less likely to be detected as a bot
CONCURRENT_BROWSERS = 10      # Number of browser instances to run simultaneously
TOTAL_LOOPS = 0               # Number of times to repeat the entire list. Set to 0 for infinite loop.
```

## 🚀 Usage

1. Add the YouTube URLs you want to boost to the `urls.txt` file (one URL per line).
2. If using proxies, ensure `PROXIES_FILE` points to a valid file or URL and set `USE_PROXIES = True`.
3. Run the script:

```bash
run.bat
```
*Alternatively, you can run `python main.py` directly from your terminal.*

## ⚠️ Disclaimer

This tool is for educational and testing purposes only. Using automated scripts to artificially inflate metrics violates YouTube's Terms of Service and may result in penalties, including the suspension or termination of your account or videos. Use at your own risk.
