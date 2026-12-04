"""One k6 subprocess per Compose runner. The authenticating proxy is the entry point."""
import html
import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
import threading
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

SCRIPTS = Path("/scripts")
UPLOADS = Path("/uploads")
MAX_UPLOAD = 1024 * 1024
RUNS = Path("/runs")
INDEX = Path(__file__).with_name("index.html")
lock = threading.Lock()
active = None


def scripts():
    entries = {}
    for directory, prefix in [(SCRIPTS, ""), (UPLOADS, "uploads/")]:
        for path in directory.iterdir():
            if path.suffix == ".js" and not path.is_symlink() and path.is_file():
                entries[prefix + path.name] = path
    return entries


def upload(name, source, size):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_. -]{0,119}\.js", name):
        raise ValueError("Use a .js filename starting with a letter or digit and containing only letters, digits, spaces, dots, underscores or hyphens.")
    if not 0 < size <= MAX_UPLOAD:
        raise ValueError("Select a nonempty file up to 1 MiB.")
    content = source.read(size)
    if len(content) != size:
        raise ValueError("Incomplete upload.")
    try:
        content.decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError("Save the script as UTF-8 before uploading.") from None
    with tempfile.NamedTemporaryFile(dir=UPLOADS) as pending:
        pending.write(content)
        pending.flush()
        try:
            os.link(pending.name, UPLOADS / name)
        except FileExistsError:
            raise RuntimeError(f"{name} already exists. Choose another filename.") from None
    return "uploads/" + name


def timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def save(folder, record):
    temp = folder / "state.tmp"
    temp.write_text(json.dumps(record))
    temp.replace(folder / "state.json")


def finish(folder, record, status, code=None):
    if not (folder / "report.html").is_file():
        log_path = folder / "console.log"
        excerpt = ""
        if log_path.is_file():
            with log_path.open("rb") as source:
                source.seek(max(0, log_path.stat().st_size - 32768))
                excerpt = source.read(32768).decode(errors="replace")
        (folder / "report.html").write_text(
            "<!doctype html><meta charset=utf-8><title>Run summary</title>"
            f"<h1>{html.escape(record['script'])}</h1><p>Status: {status}. "
            "k6 did not export a dashboard report.</p><h2>Final console output</h2>"
            f"<pre>{html.escape(excerpt)}</pre>")
    record.update(status=status, ended=timestamp(), exit_code=code)
    save(folder, record)


def watch(process, folder, record):
    global active
    code = process.wait()
    with lock:
        status = "stopped" if record["status"] == "stopping" else (
            "passed" if code == 0 else "failed")
        finish(folder, record, status, code)
        active = None


def start(data):
    global active
    script = data.get("script")
    available = scripts()
    if not isinstance(script, str) or script not in available:
        raise ValueError("Select an available .js file.")
    command = ["k6", "run"]
    target = data.get("target", "")
    if not isinstance(target, str):
        raise ValueError("Target host must be a URL.")
    target = target.strip()
    if target:
        message = "Enter an HTTP or HTTPS origin, such as https://stage.example.com:8443."
        try:
            parts = urlsplit(target)
            host = parts.hostname
            port = parts.port
        except ValueError:
            raise ValueError(message) from None
        if (parts.scheme not in ("http", "https") or not host or parts.username is not None
                or parts.path not in ("", "/") or re.search(r"[?#\\\x00-\x20\x7f]", target)
                or parts.netloc.endswith(":") or port == 0):
            raise ValueError(message)
        target = target.rstrip("/")
        command.extend(["--env", "BASE_URL=" + target])
    for field, pattern in [("vus", r"[1-9][0-9]{0,5}"),
                           ("duration", r"(?:[1-9][0-9]{0,5}(?:ms|s|m|h)){1,4}")]:
        value = data.get(field, "")
        if value == "":
            continue
        if not isinstance(value, str) or not re.fullmatch(pattern, value):
            raise ValueError(f"Invalid {field}.")
        command.extend(["--" + field, value])
    path = available[script]
    command.append(str(path))
    with lock:
        if active:
            raise RuntimeError("Another run is active.")
        run_id = uuid.uuid4().hex
        folder = RUNS / run_id
        folder.mkdir()
        record = dict(id=run_id, script=script, target=target, started=timestamp(), status="running")
        save(folder, record)
        env = dict(os.environ, K6_WEB_DASHBOARD="true", K6_WEB_DASHBOARD_HOST="0.0.0.0",
                   K6_WEB_DASHBOARD_PERIOD="1s", K6_WEB_DASHBOARD_EXPORT=str(folder / "report.html"), K6_NO_COLOR="true")
        with (folder / "console.log").open("wb") as log:
            try:
                process = subprocess.Popen(command, cwd=path.parent, env=env, stdout=log,
                                           stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
            except OSError as exc:
                log.write(str(exc).encode())
                finish(folder, record, "failed")
                raise
        active = process, folder, record
        threading.Thread(target=watch, args=active, daemon=True).start()


def stop(run_id):
    with lock:
        if not active or active[2]["id"] != run_id:
            raise RuntimeError("That run is no longer active.")
        process, folder, record = active
        if record["status"] == "stopping":
            return
        record["status"] = "stopping"
        save(folder, record)
        process.send_signal(signal.SIGINT)
        # A dashboard subscriber can keep k6 alive after the test ends.
        threading.Timer(15, process.kill).start()


class Handler(BaseHTTPRequestHandler):
    def reply(self, body, kind="application/json", status=200):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            return self.reply(INDEX.read_bytes(), "text/html; charset=utf-8")
        if self.path == "/api/state":
            with lock:
                history = [json.loads(p.read_bytes()) for p in RUNS.glob("*/state.json")]
                current = active[2]["id"] if active else None
            history.sort(key=lambda r: (r["started"], r["id"]), reverse=True)
            data = dict(scripts=sorted(scripts()), history=history, active=current,
                        dashboard=os.environ["DASHBOARD_URL"], port=os.environ["DASHBOARD_PORT"])
            return self.reply(json.dumps(data).encode())
        match = re.fullmatch(r"/runs/([0-9a-f]{32})/(tail|console\.log|report\.html)", self.path)
        if not match:
            return self.send_error(404)
        run_id, name = match.groups()
        folder = RUNS / run_id
        path = folder / ("console.log" if name == "tail" else name)
        if not path.is_file():
            return self.send_error(404)
        with path.open("rb") as source:
            if name == "tail":
                source.seek(max(0, path.stat().st_size - 32768))
                return self.reply(source.read(32768), "text/plain; charset=utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Disposition", f'attachment; filename="{run_id}-{name}"')
            self.end_headers()
            shutil.copyfileobj(source, self.wfile)

    def do_POST(self):
        # Cross-origin sites cannot set this header without a successful CORS preflight.
        if self.headers.get("X-K6-UI") != "1":
            return self.send_error(403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if self.path == "/api/upload":
                if size > MAX_UPLOAD:
                    return self.reply(b"File exceeds 1 MiB.", "text/plain", 413)
                name = unquote(self.headers.get("X-Filename", ""))
                script = upload(name, self.rfile, size)
                return self.reply(json.dumps({"script": script}).encode(), status=201)
            if not 0 < size <= 4096:
                raise ValueError("Invalid request size.")
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict):
                raise ValueError("Expected a JSON object.")
            if self.path == "/api/start":
                start(data)
            elif self.path == "/api/stop":
                stop(data.get("id"))
            else:
                return self.send_error(404)
            self.reply(b"{}")
        except (ValueError, RuntimeError) as exc:
            self.reply(str(exc).encode(), "text/plain", 409 if isinstance(exc, RuntimeError) else 400)
        except OSError:
            self.reply(b"Runner I/O error. Check run history and container logs.", "text/plain", 500)


if __name__ == "__main__":
    for state in RUNS.glob("*/state.json"):
        previous = json.loads(state.read_bytes())
        if previous["status"] in ("running", "stopping"):
            finish(state.parent, previous, "interrupted")
    ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
