import time
import os
import json


def tail_log(log_path):
    """Continuously tail and parse the nginx JSON access log."""
    while not os.path.exists(log_path):
        print(f"Waiting for log file: {log_path}")
        time.sleep(5)

    with open(log_path, "r") as f:
        f.seek(0, 2)  # go to end of file
        while True:
            line = f.readline()
            if line:
                line = line.strip()
                if line:
                    try:
                        entry = json.loads(line)
                        yield entry
                    except json.JSONDecodeError:
                        continue
            else:
                time.sleep(0.1)
