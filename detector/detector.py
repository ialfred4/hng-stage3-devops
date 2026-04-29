import time
from collections import deque


class Detector:
    def __init__(self, config, baseline):
        self.config = config
        self.baseline = baseline
        self.window_seconds = config["detection"]["window_seconds"]
        self.zscore_threshold = config["detection"]["zscore_threshold"]
        self.rate_multiplier = config["detection"]["rate_multiplier"]
        self.error_rate_multiplier = config["detection"]["error_rate_multiplier"]
        self.global_window = deque()
        self.global_error_window = deque()
        self.ip_windows = {}
        self.ip_error_windows = {}

    def add_request(self, ip, status_code):
        now = time.time()
        is_error = status_code >= 400
        self.global_window.append(now)
        if is_error:
            self.global_error_window.append(now)
        if ip not in self.ip_windows:
            self.ip_windows[ip] = deque()
            self.ip_error_windows[ip] = deque()
        self.ip_windows[ip].append(now)
        if is_error:
            self.ip_error_windows[ip].append(now)
        self._evict_old(self.global_window)
        self._evict_old(self.global_error_window)
        self._evict_old(self.ip_windows[ip])
        self._evict_old(self.ip_error_windows[ip])

    def _evict_old(self, window):
        cutoff = time.time() - self.window_seconds
        while window and window[0] < cutoff:
            window.popleft()

    def get_global_rate(self):
        self._evict_old(self.global_window)
        return len(self.global_window) / self.window_seconds

    def get_ip_rate(self, ip):
        if ip not in self.ip_windows:
            return 0
        self._evict_old(self.ip_windows[ip])
        return len(self.ip_windows[ip]) / self.window_seconds

    def get_ip_error_rate(self, ip):
        if ip not in self.ip_error_windows:
            return 0
        self._evict_old(self.ip_error_windows[ip])
        return len(self.ip_error_windows[ip]) / self.window_seconds

    def get_top_ips(self, n=10):
        rates = {}
        for ip in self.ip_windows:
            self._evict_old(self.ip_windows[ip])
            rates[ip] = len(self.ip_windows[ip])
        return sorted(rates.items(), key=lambda x: x[1], reverse=True)[:n]

    def check_ip(self, ip):
        rate = self.get_ip_rate(ip)
        error_rate = self.get_ip_error_rate(ip)
        zscore_threshold = self.zscore_threshold
        rate_multiplier = self.rate_multiplier
        if error_rate > self.baseline.effective_error_mean * self.error_rate_multiplier:
            zscore_threshold *= 0.7
            rate_multiplier *= 0.7
        anomalous, zscore = self.baseline.is_anomalous(rate, zscore_threshold, rate_multiplier)
        return anomalous, rate, zscore

    def check_global(self):
        rate = self.get_global_rate()
        anomalous, zscore = self.baseline.is_anomalous(rate, self.zscore_threshold, self.rate_multiplier)
        return anomalous, rate, zscore
