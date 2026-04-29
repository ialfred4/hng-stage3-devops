import time
import threading


class Unbanner:
    def __init__(self, blocker, notifier, config):
        self.blocker = blocker
        self.notifier = notifier
        self.ban_schedule = config["ban"]["schedule"]
        self.ban_counts = {}
        self.running = True

    def get_next_duration(self, ip):
        count = self.ban_counts.get(ip, 0)
        if count < len(self.ban_schedule):
            return self.ban_schedule[count]
        return -1

    def schedule_unban(self, ip, duration_minutes):
        if duration_minutes == -1:
            print(f"{ip} is permanently banned")
            return
        def do_unban():
            time.sleep(duration_minutes * 60)
            if ip in self.blocker.banned_ips:
                self.blocker.unban_ip(ip)
                self.notifier.send_unban_alert(ip, duration_minutes)
                print(f"Unbanned {ip} after {duration_minutes} minutes")
        thread = threading.Thread(target=do_unban, daemon=True)
        thread.start()

    def process_ban(self, ip, condition, rate, baseline_mean):
        self.ban_counts[ip] = self.ban_counts.get(ip, 0) + 1
        duration = self.get_next_duration(ip)
        success = self.blocker.ban_ip(
            ip, duration, condition, rate, baseline_mean
        )
        if success:
            self.schedule_unban(ip, duration)
        return success, duration
