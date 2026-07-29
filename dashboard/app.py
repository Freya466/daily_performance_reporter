# dashboard/app.py
# Local control panel for the Mini Reporter pipeline: wraps the existing
# scheduler/pipeline in a Flask app so it can be started once (via
# start_dashboard.bat) and controlled/observed from a browser tab instead of
# a bare terminal window. Does not change how the pipeline itself works -
# src/main.py (plain terminal mode) still works exactly as before.

import io
import os
import re
import sys
import threading
import webbrowser
from collections import deque
from datetime import datetime
from pathlib import Path

import schedule
import yaml
from flask import Flask, jsonify, request, send_from_directory, render_template

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ARCHIVE_DIR = PROJECT_ROOT / "archives"
sys.path.insert(0, str(PROJECT_ROOT))

from src.config import CONFIG_DIR, get_distribution_config  # noqa: E402
from src.distribution.email_distributor import EmailDistributor  # noqa: E402
from src.orchestrator.pipeline import ReportPipelineOrchestrator  # noqa: E402

app = Flask(__name__)

LOCK = threading.RLock()
LOG_BUFFER = deque(maxlen=1000)
STATE = {"running": False, "last_run": None}
RUN_TIME_RE = re.compile(r"^([01]?\d|2[0-3]):[0-5]\d$")
HISTORY_LIMIT = 6  # runs shown in the dashboard's Run History panel


def log(msg: str) -> None:
    """Append a line to the in-memory log the dashboard polls, and print it
    to the real terminal too (in case the console window is being watched)."""
    ts = datetime.now().strftime("%H:%M:%S")
    with LOCK:
        LOG_BUFFER.append({"ts": ts, "line": msg})
    sys.__stdout__.write(f"{msg}\n")
    sys.__stdout__.flush()


class _TeeStdout:
    """Captures print() output from the pipeline (scraping/formatting/
    sending progress) into LOG_BUFFER while still echoing to the terminal,
    so the dashboard's live log viewer shows the same thing main.py would."""

    def __init__(self):
        self._linebuf = ""

    def write(self, s):
        sys.__stdout__.write(s)
        self._linebuf += s
        while "\n" in self._linebuf:
            line, self._linebuf = self._linebuf.split("\n", 1)
            if line.strip():
                with LOCK:
                    LOG_BUFFER.append({"ts": datetime.now().strftime("%H:%M:%S"), "line": line})

    def flush(self):
        sys.__stdout__.flush()


def run_pipeline_job():
    """Runs one full pipeline execution (scrape -> format -> archive ->
    email). Safe to call from the scheduler thread or a manual '/api/run-now'
    request; refuses to overlap with an already-running job."""
    with LOCK:
        if STATE["running"]:
            log("[Dashboard] Run requested but a run is already in progress - skipped.")
            return
        STATE["running"] = True

    started = datetime.now()
    log(f"=== Run started {started.strftime('%Y-%m-%d %H:%M:%S')} ===")
    result = {"started": started.isoformat(), "status": "running"}

    old_stdout = sys.stdout
    try:
        dist_cfg = get_distribution_config()["email"]
        recipients = dist_cfg["recipients"]
        result["recipients"] = recipients

        # interactive=True: someone is watching the dashboard, so use the short
        # retry budget from distribution.yaml rather than the patient one the
        # unattended 08:00 run gets.
        pipeline = ReportPipelineOrchestrator(distributor=EmailDistributor(interactive=True))
        sys.stdout = _TeeStdout()
        try:
            pipeline.run_pipeline(recipient_list=recipients)
        finally:
            sys.stdout = old_stdout
        result["status"] = "success"
        log("=== Run finished: success ===")
    except Exception as e:
        sys.stdout = old_stdout
        result["status"] = "failed"
        result["error"] = str(e)
        log(f"=== Run finished: FAILED - {e} ===")
    finally:
        result["finished"] = datetime.now().isoformat()
        with LOCK:
            STATE["running"] = False
            STATE["last_run"] = result


def _normalize_time(t: str) -> str:
    """The `schedule` library requires a zero-padded HH:MM (e.g. '09:00'),
    but distribution.yaml historically held '9:00'. Normalize so both forms
    work instead of crashing the scheduler on startup."""
    parts = t.strip().split(":")
    if len(parts) >= 2 and parts[0].isdigit():
        parts[0] = parts[0].zfill(2)
        return ":".join(parts)
    return t


def setup_schedule():
    """(Re)builds the `schedule` job list from distribution.yaml's run_time.
    Called at startup and whenever the dashboard saves a new schedule."""
    schedule.clear()
    dist_cfg = get_distribution_config()["email"]
    run_time = dist_cfg.get("run_time")
    if run_time:
        run_time = _normalize_time(run_time)
        schedule.every().day.at(run_time).do(run_pipeline_job)
        log(f"[Scheduler] Daily run scheduled for {run_time}.")
    else:
        log("[Scheduler] No run_time configured - manual runs only.")


def scheduler_loop():
    while True:
        schedule.run_pending()
        threading.Event().wait(1)


# --- routes -----------------------------------------------------------

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/status")
def api_status():
    dist_cfg = get_distribution_config()["email"]
    next_run = None
    if schedule.jobs:
        nr = schedule.jobs[0].next_run
        next_run = nr.isoformat() if nr else None
    with LOCK:
        running = STATE["running"]
        last_run = STATE["last_run"]
    return jsonify({
        "running": running,
        "last_run": last_run,
        "next_run": next_run,
        "run_time": dist_cfg.get("run_time"),
        "recipients": dist_cfg.get("recipients", []),
        "sender": dist_cfg.get("sender"),
    })


@app.route("/api/run-now", methods=["POST"])
def api_run_now():
    with LOCK:
        if STATE["running"]:
            return jsonify({"ok": False, "error": "A run is already in progress."}), 409
    threading.Thread(target=run_pipeline_job, daemon=True).start()
    return jsonify({"ok": True})


@app.route("/api/logs")
def api_logs():
    since = request.args.get("since", 0, type=int)
    with LOCK:
        items = list(LOG_BUFFER)
    return jsonify({"logs": items[since:], "total": len(items)})


@app.route("/api/history")
def api_history():
    grouped = {}
    if ARCHIVE_DIR.exists():
        for f in ARCHIVE_DIR.glob("executive_report_*"):
            m = re.match(r"executive_report_(\d{8}_\d{6})\.(html|pdf)$", f.name)
            if not m:
                continue
            ts, ext = m.groups()
            grouped.setdefault(ts, {})[ext] = f.name

    history = []
    for ts in sorted(grouped.keys(), reverse=True)[:HISTORY_LIMIT]:
        entry = grouped[ts]
        try:
            dt = datetime.strptime(ts, "%Y%m%d_%H%M%S")
            display = dt.strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            display = ts
        history.append({
            "timestamp": ts,
            "display": display,
            "html": entry.get("html"),
            "pdf": entry.get("pdf"),
        })
    return jsonify({"history": history})


@app.route("/api/reports/<path:filename>")
def api_report_file(filename):
    safe_name = os.path.basename(filename)  # guard against path traversal
    return send_from_directory(str(ARCHIVE_DIR), safe_name)


@app.route("/api/config", methods=["GET"])
def api_config_get():
    dist_cfg = get_distribution_config()["email"]
    return jsonify({
        "recipients": dist_cfg.get("recipients", []),
        "run_time": dist_cfg.get("run_time"),
        "sender": dist_cfg.get("sender"),
    })


@app.route("/api/config", methods=["POST"])
def api_config_post():
    data = request.get_json(force=True, silent=True) or {}
    path = CONFIG_DIR / "distribution.yaml"
    with open(path, "r", encoding="utf-8") as f:
        full = yaml.safe_load(f)

    if "recipients" in data:
        cleaned = [r.strip() for r in (data["recipients"] or []) if r and r.strip()]
        if not cleaned:
            return jsonify({"ok": False, "error": "At least one recipient is required."}), 400
        full["email"]["recipients"] = cleaned

    if "run_time" in data:
        run_time = (data["run_time"] or "").strip()
        if run_time and not RUN_TIME_RE.match(run_time):
            return jsonify({"ok": False, "error": "run_time must be HH:MM in 24h format."}), 400
        full["email"]["run_time"] = _normalize_time(run_time) if run_time else None

    with open(path, "w", encoding="utf-8") as f:
        yaml.safe_dump(full, f, sort_keys=False, allow_unicode=True)

    setup_schedule()
    log("[Config] Recipients/schedule updated from the dashboard.")
    return jsonify({"ok": True})


if __name__ == "__main__":
    os.chdir(PROJECT_ROOT)  # so ReportStorage's relative "archives" dir matches ARCHIVE_DIR
    setup_schedule()
    threading.Thread(target=scheduler_loop, daemon=True).start()
    threading.Timer(1.2, lambda: webbrowser.open("http://127.0.0.1:5000")).start()
    log("[Dashboard] Starting on http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=5000, debug=False)
