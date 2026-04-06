import time
import random
import logging
import sys
import re
import threading
import math
import shutil
import tempfile
import os

# Monkey patch for distutils.version.LooseVersion (Removed in Python 3.12+)
try:
    from distutils.version import LooseVersion
except ImportError:
    import types
    if 'distutils' not in sys.modules:
        sys.modules['distutils'] = types.ModuleType('distutils')
    if 'distutils.version' not in sys.modules:
        sys.modules['distutils.version'] = types.ModuleType('distutils.version')
    
    class LooseVersionMock:
        def __init__(self, vstring):
            self.vstring = str(vstring)
            self.version = [int(p) if p.isdigit() else p for p in re.split(r'([0-9]+)', self.vstring) if p and p != '.']
        def __eq__(self, other):
            return hasattr(other, 'version') and self.version == other.version
        def __lt__(self, other):
            return hasattr(other, 'version') and self.version < other.version
        def __le__(self, other):
            return hasattr(other, 'version') and self.version <= other.version
        def __gt__(self, other):
            return hasattr(other, 'version') and self.version > other.version
        def __ge__(self, other):
            return hasattr(other, 'version') and self.version >= other.version

    sys.modules['distutils.version'].LooseVersion = LooseVersionMock

import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("view_bot.log", encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)

# --- Configuration ---
URLS_FILE = "urls.txt"
PROXIES_FILE = "https://github.com/proxifly/free-proxy-list/blob/main/proxies/all/data.txt"
USE_PROXIES = False            # Set to True to rotate proxies per browser
LOW_RESOURCE_MODE = True      # Block images and gpu to save CPU/RAM
TRAFFIC_SOURCE = "direct"     # "direct" or "search" (finds video via YouTube search)
MIN_WATCH_TIME = 60   # minimum watch time in seconds
MAX_WATCH_TIME = 180  # maximum watch time in seconds
HEADLESS = False      # Visible browser is less likely to be detected as a bot
CONCURRENT_BROWSERS = 10  # Number of browser instances to run simultaneously
TOTAL_LOOPS = 0         # Number of times to repeat the entire list. Set to 0 for infinite loop.

def load_and_shuffle_urls(filename):
    """Loads URLs from a file and returns them in random order."""
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            urls = [line.strip() for line in f if line.strip() and not line.startswith('#')]
        random.shuffle(urls)
        return urls
    except FileNotFoundError:
        logging.error(f"Could not find {filename}. Please create it and add YouTube URLs.")
        return []

def load_proxies(source):
    """Loads a list of proxies from a local file or a web URL."""
    if not USE_PROXIES: return []
    try:
        if source.startswith('http'):
            import urllib.request
            # Auto-convert github.com/blob to raw.githubusercontent for direct text fetching
            if "github.com" in source and "/blob/" in source:
                source = source.replace("github.com", "raw.githubusercontent.com").replace("/blob/", "/")
            
            logging.info(f"Downloading fresh proxies from {source}...")
            req = urllib.request.Request(source, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=10) as response:
                content = response.read().decode('utf-8')
            px = [line.strip() for line in content.split('\n') if line.strip() and not line.startswith('#')]
            logging.info(f"Successfully loaded {len(px)} fresh proxies.")
            return px
        else:
            with open(source, 'r', encoding='utf-8') as f:
                px = [line.strip() for line in f if line.strip() and not line.startswith('#')]
            logging.info(f"Loaded {len(px)} local proxies.")
            return px
    except Exception as e:
        logging.warning(f"Failed to load proxies from {source}: {e}. Running without proxies.")
        return []

def extract_video_id(url):
    """Fallback ID extractor for youtube URLs."""
    if "v=" in url: return url.split("v=")[1][:11]
    elif "youtu.be/" in url: return url.split("youtu.be/")[1][:11]
    return url.split("/")[-1][:11]

def random_scroll(driver):
    """Simulates a human scrolling up and down the page."""
    try:
        total_height = int(driver.execute_script("return document.body.scrollHeight"))
        for _ in range(random.randint(1, 3)):
            # Scroll down a random amount
            random_y = random.randint(300, min(1000, total_height))
            driver.execute_script(f"window.scrollBy(0, {random_y});")
            time.sleep(random.uniform(1.0, 3.0))
            
            # Scroll back up a bit
            upscroll = random.randint(100, 300)
            driver.execute_script(f"window.scrollBy(0, -{upscroll});")
            time.sleep(random.uniform(1.0, 3.0))
    except Exception as e:
        logging.debug(f"Scrolling error: {e}")

def watch_video(url, driver):
    """Navigates to the video and watches it for a randomized duration."""
    logging.info(f"Navigating to {url}")
    try:
        if TRAFFIC_SOURCE == "search":
            vid = extract_video_id(url)
            driver.get("https://www.youtube.com")
            time.sleep(random.uniform(2.0, 4.0))
            
            try:
                search_box = WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.NAME, "search_query"))
                )
                search_box.click()
                search_box.clear()
                for char in vid:
                    search_box.send_keys(char)
                    time.sleep(random.uniform(0.05, 0.2)) # mimic human typing
                    
                search_box.send_keys(Keys.RETURN)
                
                time.sleep(random.uniform(3.0, 5.0))
                
                # Click the video link in search results
                video_link = WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.XPATH, f"//a[contains(@href, '{vid}')]"))
                )
                driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", video_link)
                time.sleep(random.uniform(1.0, 3.0))
                video_link.click()
                logging.info("Spoofed Traffic Source via YouTube Search!")
            except Exception as search_err:
                logging.warning(f"Search spoofing failed, defaulting to direct URL. {search_err}")
                driver.get(url)
        else:
            driver.get(url)
            
        # Wait until the video player is present, up to 10 seconds
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.ID, "movie_player"))
        )
        
        time.sleep(random.uniform(2.0, 4.0)) 
        
        try:
            player = driver.find_element(By.ID, "movie_player")
            player.click()
            logging.info("Clicked movie player to ensure focus/play.")
        except Exception:
            logging.debug("Could not click the movie player.")

        # Simulate early engagement by scrolling down to comments
        random_scroll(driver)

        watch_duration = random.randint(MIN_WATCH_TIME, MAX_WATCH_TIME)
        logging.info(f"Watching for {watch_duration} seconds...")
        
        # Wait out the duration in chunks, checking for ads and engaging
        elapsed = 0
        while elapsed < watch_duration:
            chunk = random.randint(5, 10) # check more frequently for ads
            time.sleep(chunk)
            elapsed += chunk
            
            # Ad checking
            try:
                ad_skip = driver.find_elements(By.CLASS_NAME, "ytp-ad-skip-button-modern")
                if not ad_skip:
                    ad_skip = driver.find_elements(By.CLASS_NAME, "ytp-skip-ad-button")
                if not ad_skip:
                    ad_skip = driver.find_elements(By.CLASS_NAME, "ytp-ad-skip-button")
                
                if ad_skip and ad_skip[0].is_displayed():
                    time.sleep(random.uniform(0.5, 1.5))
                    ad_skip[0].click()
                    logging.info("Skipped an ad!")
            except Exception:
                pass
            
            # Random engagement
            rand_action = random.random()
            if rand_action < 0.15: # 15% chance to scroll
                logging.info(f"  Random scrolling at {elapsed}s...")
                random_scroll(driver)
            elif rand_action < 0.20: # 5% chance to toggle fullscreen
                try:
                    driver.find_element(By.TAG_NAME, 'body').send_keys('f')
                    logging.info("  Toggled fullscreen!")
                except:
                    pass

        logging.info(f"Finished watching {url} for {elapsed} seconds.")
        return True

    except Exception as e:
        logging.error(f"Error while watching {url}: {e}")
        return False

def worker(urls_chunk, worker_id, proxies_list=None):
    if not urls_chunk:
        return
        
    logging.info(f"[Worker {worker_id}] Started with {len(urls_chunk)} URLs.")
    
    def get_driver(px):
        options = uc.ChromeOptions()
        if HEADLESS:
            options.add_argument('--headless')
            
        if px:
            if "://" not in px:
                px = f"http://{px}"
            options.add_argument(f'--proxy-server={px}')
            
        if LOW_RESOURCE_MODE:
            options.add_experimental_option("prefs", {"profile.managed_default_content_settings.images": 2})
            options.add_argument("--disable-gpu")
            
        t_dir = tempfile.mkdtemp(prefix="viewbot_")
        try:
            d = uc.Chrome(options=options, version_main=146, user_data_dir=t_dir)
            sizes = [(1920, 1080), (1366, 768), (1440, 900), (1280, 720), (1536, 864)]
            w, h = random.choice(sizes)
            d.set_window_size(w, h)
            return d, t_dir
        except Exception as e:
            try: shutil.rmtree(t_dir, ignore_errors=True)
            except: pass
            raise e
        
    driver = None
    t_dir = None
    current_proxy = random.choice(proxies_list) if proxies_list else None
    
    try:
        driver, t_dir = get_driver(current_proxy)
        logging.info(f"[Worker {worker_id}] Initialized with Proxy: {current_proxy or 'Direct'}")
        
        i = 0
        while i < len(urls_chunk):
            url = urls_chunk[i]
            logging.info(f"[Worker {worker_id}] URL {i+1}/{len(urls_chunk)}: {url}")
            
            success = watch_video(url, driver)
            
            if not success and proxies_list:
                logging.warning(f"[Worker {worker_id}] Video failed (Proxy likely dead). Retrieving new proxy...")
                try: driver.quit()
                except: pass
                try: shutil.rmtree(t_dir, ignore_errors=True)
                except: pass
                
                current_proxy = random.choice(proxies_list)
                logging.info(f"[Worker {worker_id}] Relaunching browser with NEW proxy: {current_proxy}")
                driver, t_dir = get_driver(current_proxy)
                # Keep i the same so it retries the exact same URL
            elif not success and not proxies_list:
                logging.warning(f"[Worker {worker_id}] Video failed (Direct connection). Proceeding to next.")
                i += 1
            else:
                i += 1
                if i < len(urls_chunk):
                    pause = random.uniform(5.0, 15.0)
                    time.sleep(pause)

    except Exception as e:
        logging.critical(f"[Worker {worker_id}] Critical browser error: {e}")
    finally:
        if driver:
            logging.info(f"[Worker {worker_id}] Closing browser.")
            try: driver.quit()
            except: pass
        if t_dir:
            try: shutil.rmtree(t_dir, ignore_errors=True)
            except: pass


def main():
    # Clean up orphaned temp directories from previous crashed runs
    temp_dir = tempfile.gettempdir()
    try:
        for dirname in os.listdir(temp_dir):
            if dirname.startswith("viewbot_"):
                try: shutil.rmtree(os.path.join(temp_dir, dirname), ignore_errors=True)
                except: pass
    except Exception as e:
        logging.warning(f"Could not clean old temp folders: {e}")

    base_urls = load_and_shuffle_urls(URLS_FILE)
    if not base_urls:
        logging.info("No URLs found to process. Exiting.")
        return

    logging.info(f"Loaded {len(base_urls)} URLs. Starting automation.")
    
    loop_count = 0
    while True:
        loop_count += 1
        logging.info(f"\n--- Starting Loop {loop_count} ---")
        
        # Freshly fetch proxies on every loop! (Great for live GitHub auto-updating proxies)
        proxies = load_proxies(PROXIES_FILE)
        
        # Create a fresh, shuffled copy of URLs for this loop
        urls = list(base_urls)
        random.shuffle(urls)
        
        if CONCURRENT_BROWSERS <= 1:
            worker(urls, 1, proxies)
        else:
            # Split urls into chunks for each worker
            chunk_size = math.ceil(len(urls) / CONCURRENT_BROWSERS)
            chunks = [urls[i:i + chunk_size] for i in range(0, len(urls), chunk_size)]
            
            threads = []
            for i, chunk in enumerate(chunks):
                # Only span threads for chunks that actually have URLs
                if chunk:
                    t = threading.Thread(target=worker, args=(chunk, i+1, proxies))
                    threads.append(t)
                    t.start()
                    # Stagger the start time of each browser to avoid slamming CPU at the exact same moment
                    time.sleep(random.uniform(3.0, 7.0))
                
            # Wait for all workers to finish
            for t in threads:
                t.join()
                
        logging.info(f"--- Loop {loop_count} completed ---")
        
        if TOTAL_LOOPS > 0 and loop_count >= TOTAL_LOOPS:
            break
            
        # Take a short break before starting the next full loop
        pause_between_loops = random.uniform(15.0, 30.0)
        logging.info(f"Waiting {pause_between_loops:.2f} seconds before starting the next loop...")
        time.sleep(pause_between_loops)
            
    logging.info("All loops finished. Exiting.")

if __name__ == "__main__":
    main()
