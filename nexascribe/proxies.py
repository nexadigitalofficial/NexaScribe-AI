import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
from youtube_transcript_api import YouTubeTranscriptApi

class TimeoutSession(requests.Session):
    def __init__(self, timeout=5):
        super().__init__()
        self.timeout = timeout

    def request(self, *args, **kwargs):
        if 'timeout' not in kwargs or kwargs['timeout'] is None:
            kwargs['timeout'] = self.timeout
        return super().request(*args, **kwargs)

class ProxyPoolManager:
    def __init__(self, max_workers=50):
        self.max_workers = max_workers
        self.working_proxies = []

    def fetch_proxy_list(self):
        print("[NexaScribe] Fetching global proxy feeds...")
        sources = [
            'https://api.proxyscrape.com/v2/?request=getproxies&protocol=http&timeout=3000&country=all&ssl=all&anonymity=all',
            'https://raw.githubusercontent.com/TheSpeedX/SOCKS-List/master/http.txt',
            'https://raw.githubusercontent.com/clarketm/proxy-list/master/proxy-list-raw.txt',
            'https://raw.githubusercontent.com/proxifly/free-proxy-list/main/proxies/protocols/http/data.txt'
        ]
        proxies = set()
        for url in sources:
            try:
                r = requests.get(url, timeout=5)
                if r.status_code == 200:
                    for l in r.text.strip().splitlines():
                        l = l.strip()
                        if ':' in l and not l.startswith('#'):
                            proxies.add(l)
            except Exception:
                pass
        print(f"[NexaScribe] Harvested {len(proxies)} unique proxy addresses.")
        return list(proxies)

    def _verify_proxy(self, proxy, test_video_id="oi-FLraVslM"):
        p = {'http': f'http://{proxy}', 'https': f'http://{proxy}'}
        try:
            session = TimeoutSession(timeout=5)
            session.proxies = p
            ytt = YouTubeTranscriptApi(http_client=session)
            ytt.list(test_video_id).find_transcript(['tr', 'en']).fetch()
            return proxy, session, ytt
        except Exception:
            return None, None, None

    def refresh_pool(self, target_count=20):
        raw_list = self.fetch_proxy_list()
        print(f"[NexaScribe] Verifying proxy pool in parallel ({self.max_workers} threads)...")
        verified = []
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = [executor.submit(self._verify_proxy, p) for p in raw_list[:600]]
            for future in as_completed(futures):
                proxy, session, ytt = future.result()
                if proxy:
                    print(f"  [+] Proxy Verified: {proxy}")
                    verified.append((proxy, session, ytt))
                    if len(verified) >= target_count:
                        break
        print(f"[NexaScribe] Pool ready with {len(verified)} verified high-speed proxies.")
        self.working_proxies = verified
        return self.working_proxies
