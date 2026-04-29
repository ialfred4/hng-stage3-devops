import requests
import time


class Notifier:
    def __init__(self, webhook_url):
        self.webhook_url = webhook_url

    def send(self, message):
        try:
            requests.post(
                self.webhook_url,
                json={"text": message},
                timeout=10
            )
        except Exception as e:
            print(f"Failed to send Slack alert: {e}")

    def send_ban_alert(self, ip, condition, rate, baseline_mean, duration_minutes):
        duration_str = f"{duration_minutes} minutes" if duration_minutes > 0 else "PERMANENT"
        timestamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        message = (
            f":rotating_light: *IP BANNED*\n"
            f"*IP:* {ip}\n"
            f"*Condition:* {condition}\n"
            f"*Current Rate:* {rate:.2f} req/s\n"
            f"*Baseline:* {baseline_mean:.2f} req/s\n"
            f"*Ban Duration:* {duration_str}\n"
            f"*Timestamp:* {timestamp}"
        )
        self.send(message)

    def send_unban_alert(self, ip, duration_minutes):
        timestamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        message = (
            f":white_check_mark: *IP UNBANNED*\n"
            f"*IP:* {ip}\n"
            f"*Was banned for:* {duration_minutes} minutes\n"
            f"*Timestamp:* {timestamp}"
        )
        self.send(message)

    def send_global_alert(self, rate, baseline_mean, condition):
        timestamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        message = (
            f":warning: *GLOBAL TRAFFIC ANOMALY*\n"
            f"*Condition:* {condition}\n"
            f"*Current Rate:* {rate:.2f} req/s\n"
            f"*Baseline:* {baseline_mean:.2f} req/s\n"
            f"*Timestamp:* {timestamp}"
        )
        self.send(message)
