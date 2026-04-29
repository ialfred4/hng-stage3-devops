import time
import psutil
from flask import Flask, jsonify, render_template_string

app = Flask(__name__)

HTML = """<!DOCTYPE html>
<html>
<head>
<title>HNG Detector</title>
<meta http-equiv="refresh" content="3">
<style>
body{font-family:Arial;background:#1a1a2e;color:#eee;padding:20px;}
h1{color:#e94560;}
.card{background:#16213e;border-radius:8px;padding:15px;margin:10px 0;}
table{width:100%;border-collapse:collapse;}
th{background:#0f3460;padding:8px;text-align:left;}
td{padding:8px;border-bottom:1px solid #333;}
.banned{color:#ff4444;}
</style>
</head>
<body>
<h1>HNG Anomaly Detection Dashboard</h1>
<div class="card">
<h2>System Status</h2>
<p>Uptime: {{ uptime }}</p>
<p>Global Rate: {{ global_rate }} req/s</p>
<p>CPU: {{ cpu }}%</p>
<p>Memory: {{ memory }}%</p>
<p>Baseline Mean: {{ mean }} req/s</p>
<p>Baseline Stddev: {{ stddev }}</p>
</div>
<div class="card">
<h2>Banned IPs ({{ banned_count }})</h2>
<table>
<tr><th>IP</th><th>Condition</th><th>Rate</th><th>Duration</th></tr>
{% for ip, info in banned_ips.items() %}
<tr>
<td class="banned">{{ ip }}</td>
<td>{{ info.condition }}</td>
<td>{{ "%.2f"|format(info.rate) }} req/s</td>
<td>{{ info.duration_minutes }}min</td>
</tr>
{% endfor %}
</table>
</div>
<div class="card">
<h2>Top 10 Source IPs</h2>
<table>
<tr><th>IP</th><th>Requests</th></tr>
{% for ip, count in top_ips %}
<tr><td>{{ ip }}</td><td>{{ count }}</td></tr>
{% endfor %}
</table>
</div>
</body>
</html>"""


def format_uptime(seconds):
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    return str(h) + "h " + str(m) + "m " + str(s) + "s"


def create_app(detector, baseline, blocker):
    start_time = time.time()

    @app.route("/")
    def index():
        uptime = time.time() - start_time
        banned_ips = blocker.get_banned_ips()
        return render_template_string(
            HTML,
            uptime=format_uptime(uptime),
            global_rate=round(detector.get_global_rate(), 2),
            cpu=psutil.cpu_percent(),
            memory=psutil.virtual_memory().percent,
            mean=round(baseline.effective_mean, 2),
            stddev=round(baseline.effective_stddev, 2),
            banned_ips=banned_ips,
            banned_count=len(banned_ips),
            top_ips=detector.get_top_ips(10)
        )

    @app.route("/api/stats")
    def stats():
        return jsonify({
            "global_rate": round(detector.get_global_rate(), 2),
            "banned_ips": list(blocker.get_banned_ips().keys()),
            "top_ips": detector.get_top_ips(10),
            "baseline_mean": round(baseline.effective_mean, 2),
            "baseline_stddev": round(baseline.effective_stddev, 2),
            "cpu": psutil.cpu_percent(),
            "memory": psutil.virtual_memory().percent,
            "uptime": round(time.time() - start_time, 0)
        })

    return app
