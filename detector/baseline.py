import time
import math
from collections import deque


class BaselineTracker:
    def __init__(self, window_minutes=30, recalc_seconds=60):
        self.window_minutes = window_minutes
        self.recalc_seconds = recalc_seconds
        # Store per-second counts for last 30 minutes
        self.counts = deque()
        self.error_counts = deque()
        self.last_recalc = time.time()
        self.effective_mean = 1.0
        self.effective_stddev = 1.0
        self.effective_error_mean = 0.1
        # Per-hour slots
        self.hourly_slots = {}
        self.hourly_error_slots = {}

    def add_count(self, count, error_count=0):
        """Add a per-second count to the baseline window."""
        now = time.time()
        hour = int(now // 3600)

        # Add to deque
        self.counts.append((now, count))
        self.error_counts.append((now, error_count))

        # Update hourly slot
        if hour not in self.hourly_slots:
            self.hourly_slots[hour] = []
            self.hourly_error_slots[hour] = []
        self.hourly_slots[hour].append(count)
        self.hourly_error_slots[hour].append(error_count)

        # Evict old entries outside window
        cutoff = now - (self.window_minutes * 60)
        while self.counts and self.counts[0][0] < cutoff:
            self.counts.popleft()
        while self.error_counts and self.error_counts[0][0] < cutoff:
            self.error_counts.popleft()

        # Recalculate if needed
        if now - self.last_recalc >= self.recalc_seconds:
            self.recalculate()
            self.last_recalc = now

    def recalculate(self):
        """Recalculate mean and stddev from current window."""
        now = time.time()
        current_hour = int(now // 3600)

        # Prefer current hour if enough data
        if current_hour in self.hourly_slots:
            slot_data = self.hourly_slots[current_hour]
            slot_error_data = self.hourly_error_slots[current_hour]
            if len(slot_data) >= 30:
                values = slot_data
                error_values = slot_error_data
            else:
                values = [c for _, c in self.counts]
                error_values = [c for _, c in self.error_counts]
        else:
            values = [c for _, c in self.counts]
            error_values = [c for _, c in self.error_counts]

        if not values:
            return

        # Calculate mean
        mean = sum(values) / len(values)
        self.effective_mean = max(mean, 1.0)

        # Calculate stddev
        variance = sum((x - mean) ** 2 for x in values) / len(values)
        self.effective_stddev = max(math.sqrt(variance), 0.5)

        # Calculate error mean
        if error_values:
            error_mean = sum(error_values) / len(error_values)
            self.effective_error_mean = max(error_mean, 0.1)

        return self.effective_mean, self.effective_stddev

    def get_zscore(self, rate):
        """Calculate z-score for a given rate."""
        if self.effective_stddev == 0:
            return 0
        return (rate - self.effective_mean) / self.effective_stddev

    def is_anomalous(self, rate, zscore_threshold=3.0, rate_multiplier=5.0):
        """Check if a rate is anomalous."""
        zscore = self.get_zscore(rate)
        is_zscore = zscore > zscore_threshold
        is_multiplier = rate > (self.effective_mean * rate_multiplier)
        return is_zscore or is_multiplier, zscore
