import json
import time
import threading
import yaml
from monitor import tail_log
from baseline import BaselineTracker
from detector import Detector
from blocker import Blocker
from unbanner import Unbanner
from notifier import Notifier
from dashboard import create_app

with open("config.yaml", "r") as f:
    config = yaml.safe_load(f)

notifier = Notifier(config["slack"]["webhook_url"])
baseline = BaselineTracker(
    config["detection"]["baseline_window_minutes"],
    config["detection"]["baseline_recalc_seconds"]
)
blocker = Blocker(config["audit"]["path"])
detector = Detector(config, baseline)
unbanner = Unbanner(blocker, notifier, config)

recently_alerted = {}
recently_banned = {}


def detection_loop():
    per_second_count = 0
    per_second_errors = 0
    last_second = time.time()

    for line in tail_log(config["log"]["path"]):
        try:
            data = json.loads(line)
            ip = data.get("source_ip", "")
            status = int(data.get("status", 200))

            if not ip:
                continue

            detector.add_request(ip, status)
            per_second_count += 1
            if status >= 400:
                per_second_errors += 1

            now = time.time()
            if now - last_second >= 1.0:
                baseline.add_count(per_second_count, per_second_errors)
                per_second_count = 0
                per_second_errors = 0
                last_second = now

            if ip in blocker.banned_ips:
                continue

            anomalous, rate, zscore = detector.check_ip(ip)
            if anomalous:
                last_ban = recently_banned.get(ip, 0)
                if now - last_ban > 10:
                    recently_banned[ip] = now
                    success, duration = unbanner.process_ban(
                        ip,
                        "ip_rate_anomaly zscore=" + str(round(zscore, 2)),
                        rate,
                        baseline.effective_mean
                    )
                    if success:
                        notifier.send_ban_alert(
                            ip,
                            "ip_rate_anomaly",
                            rate,
                            baseline.effective_mean,
                            duration
                        )

            g_anomalous, g_rate, g_zscore = detector.check_global()
            if g_anomalous:
                last_alert = recently_alerted.get("global", 0)
                if now - last_alert > 60:
                    recently_alerted["global"] = now
                    notifier.send_global_alert(
                        g_rate,
                        baseline.effective_mean,
                        g_zscore
                    )

        except Exception as e:
            print("Error: " + str(e))
            continue


def run_dashboard():
    flask_app = create_app(detector, baseline, blocker)
    flask_app.run(host="0.0.0.0", port=5000, debug=False)


if __name__ == "__main__":
    print("Starting HNG Anomaly Detector...")
    dash_thread = threading.Thread(target=run_dashboard, daemon=True)
    dash_thread.start()
    print("Dashboard running on port 5000")
    print("Monitoring: " + config["log"]["path"])
    detection_loop()

