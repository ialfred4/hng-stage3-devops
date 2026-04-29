import subprocess
import time


class Blocker:
    def __init__(self, audit_log_path):
        self.audit_log_path = audit_log_path
        self.banned_ips = {}

    def ban_ip(self, ip, duration_minutes, condition, rate, baseline_mean):
        if ip in self.banned_ips:
            return False
        try:
            subprocess.run(
                ["iptables", "-I", "INPUT", "-s", ip, "-j", "DROP"],
                check=True, capture_output=True
            )
            self.banned_ips[ip] = {
                "banned_at": time.time(),
                "duration_minutes": duration_minutes,
                "condition": condition,
                "rate": rate,
                "baseline": baseline_mean,
                "ban_count": 1
            }
            self._write_audit(ip, "BAN", condition, rate, baseline_mean, duration_minutes)
            return True
        except Exception as e:
            print(f"Failed to ban {ip}: {e}")
            return False

    def unban_ip(self, ip):
        try:
            subprocess.run(
                ["iptables", "-D", "INPUT", "-s", ip, "-j", "DROP"],
                check=True, capture_output=True
            )
            if ip in self.banned_ips:
                info = self.banned_ips.pop(ip)
                self._write_audit(
                    ip, "UNBAN", info["condition"],
                    info["rate"], info["baseline"],
                    info["duration_minutes"]
                )
            return True
        except Exception as e:
            print(f"Failed to unban {ip}: {e}")
            return False

    def get_banned_ips(self):
        return dict(self.banned_ips)

    def _write_audit(self, ip, action, condition, rate, baseline, duration):
        timestamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        duration_str = f"{duration}min" if duration > 0 else "permanent"
        entry = (
            f"[{timestamp}] {action} {ip} | "
            f"condition={condition} | "
            f"rate={rate:.2f} | "
            f"baseline={baseline:.2f} | "
            f"duration={duration_str}\n"
        )
        with open(self.audit_log_path, "a") as f:
            f.write(entry)
        print(entry.strip())
