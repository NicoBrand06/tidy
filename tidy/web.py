"""Tidy in your web browser: `tidy web` (what the Tidy app runs).

A small web server runs on your own Mac, at an address only your Mac can reach
(127.0.0.1), and your browser opens a page with buttons instead of commands.
The page uses exactly the same plan / run / undo code as the command line, so
the same promises hold: preview first, never delete, never overwrite, log
every move, undo anytime.

Safety for the server itself:
- It only listens on 127.0.0.1, so other computers can't reach it.
- Every request must carry a secret token that only the page Tidy opened knows,
  so other websites you visit can't send it commands.
- It checks the Host header, so a web page can't trick the browser into
  treating Tidy's address as its own (DNS rebinding).
"""

import json
import secrets
import socket
import subprocess
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Dict, List, Optional

from tidy.demo import make_demo_folder
from tidy.mover import run_plan
from tidy.planner import DUPLICATES_DEST, Plan, build_plan, change_destination
from tidy.rules import RulesError, check_dest, find_rules_file, load_rules, tidy_home
from tidy.undo import UndoError, find_last_run, read_log, undo_run

PAGE = Path(__file__).resolve().parent / "web.html"
HOME_FOLDERS = ["Downloads", "Desktop", "Documents"]
DEMO_NAME = "tidy-demo"
IDLE_MINUTES = 30  # the server stops itself if the page is left alone this long


class ApiError(Exception):
    """Something the person can fix. The message is shown on the page."""


# --- What the page can ask for. Plain functions, so they're easy to test. ---

def api_folders(_request: dict) -> dict:
    home = Path("~").expanduser()
    folders = [
        {"name": name, "path": str(home / name)}
        for name in HOME_FOLDERS if (home / name).is_dir()
    ]
    folders.append({"name": "Practice folder (fake files, safe to try)",
                    "path": str(home / DEMO_NAME), "practice": True})
    return {"folders": folders}


def api_plan(request: dict) -> dict:
    """Preview: where each file would go. Moves nothing."""
    folder = _folder(request, make_practice=True)
    plan, rules = _plan(folder, request)
    destinations = set(plan) | {rule.dest for rule in rules.rules} | {rules.fallback}
    destinations.discard(DUPLICATES_DEST)
    files = [
        {
            "name": file.name,
            "dest": dest,
            "duplicate_of": plan.duplicates[file].name if file in plan.duplicates else None,
        }
        for dest, items in plan.items() for file in items
    ]
    # Real folders first, then Misc, then the _to_delete folders to check.
    files.sort(key=lambda f: (f["dest"].startswith("_"), f["dest"] == rules.fallback,
                              f["dest"].lower(), f["name"].lower()))
    return {
        "folder": str(folder),
        "files": files,
        "destinations": sorted(destinations, key=lambda d: (d.startswith("_"), d.lower())),
        "can_undo": find_last_run(folder) is not None,
    }


def api_run(request: dict) -> dict:
    """Tidy up: move the files the person saw, to where they chose."""
    folder = _folder(request)
    plan, _rules = _plan(folder, request)

    # Only files that were on the page get moved. A file that arrived after
    # the preview stays put, because the person never saw where it would go.
    seen: Dict[str, Optional[str]] = request.get("files") or {}
    for dest in list(plan):
        for file in list(plan[dest]):
            if file.name not in seen:
                change_destination(plan, file, None)
                continue
            wanted = seen[file.name]
            if wanted == dest:
                continue
            if wanted is not None:
                try:
                    check_dest(wanted, f"The folder for {file.name}")
                except RulesError as error:
                    raise ApiError(str(error))
            try:
                change_destination(plan, file, wanted)
            except ValueError as error:
                raise ApiError(str(error))

    result = run_plan(folder, plan)
    return {"moved": len(result.moved), "skipped": result.skipped, "log": str(result.log_path)}


def api_undo(request: dict) -> dict:
    """Put back the files from the newest run that hasn't been undone."""
    folder = _folder(request)
    try:
        log_path = find_last_run(folder)
        if log_path is None:
            raise ApiError("There's nothing to undo in this folder.")
        read_log(log_path)
    except UndoError as error:
        raise ApiError(str(error))
    result = undo_run(folder, log_path)
    return {"restored": len(result.restored), "skipped": result.skipped}


def _folder(request: dict, make_practice: bool = False) -> Path:
    text = str(request.get("folder") or "").strip()
    if not text:
        raise ApiError("Pick a folder first.")
    folder = Path(text).expanduser()
    if make_practice and folder == Path("~").expanduser() / DEMO_NAME:
        if not (folder.is_dir() and any(folder.iterdir())):
            make_demo_folder(folder)
    if not folder.is_dir():
        raise ApiError(f"Can't find the folder {folder}. Check the spelling.")
    return folder.resolve()


def _plan(folder: Path, request: dict):
    try:
        # Your ~/.tidy/rules.yaml if you made one, otherwise the built-in sorting.
        rules = load_rules(find_rules_file(None, tidy_home()))
    except RulesError as error:
        raise ApiError(str(error))
    return build_plan(folder, rules, find_dupes=bool(request.get("duplicates", True))), rules


# macOS's own link to System Settings > Privacy & Security > Files & Folders.
FILES_AND_FOLDERS = "x-apple.systempreferences:com.apple.preference.security?Privacy_FilesAndFolders"


def permission_help(path) -> dict:
    """What the page shows when macOS hasn't allowed Tidy into a folder yet."""
    name = Path(path).name if path else "that folder"
    return {
        "error": f"Your Mac hasn't let Tidy into {name} yet.",
        "permission": True,
        "steps": [
            "Click Open Privacy Settings below.",
            f"Under Files & Folders, find Terminal and turn on {name}.",
            "Come back here and click Try again.",
        ],
    }


def open_privacy_settings() -> bool:
    """Open the Files & Folders page of System Settings (Mac only). Changes nothing by itself."""
    if sys.platform != "darwin":
        return False
    subprocess.run(["open", FILES_AND_FOLDERS], check=False)
    return True


ROUTES = {
    "/api/folders": api_folders,
    "/api/plan": api_plan,
    "/api/run": api_run,
    "/api/undo": api_undo,
}


# --- The web server ---

def make_handler(token: str, allowed_hosts: List[str], on_activity, on_quit):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):  # keep Terminal (if any) quiet
            pass

        def _send(self, status: int, body: bytes, kind: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Frame-Options", "DENY")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, status: int, data: dict) -> None:
            self._send(status, json.dumps(data).encode(), "application/json")

        def _host_ok(self) -> bool:
            return self.headers.get("Host", "") in allowed_hosts

        def do_GET(self):
            if not self._host_ok():
                return self._send(403, b"Forbidden", "text/plain")
            on_activity()
            if self.path.split("?")[0] == "/":
                return self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            self._send(404, b"Not found", "text/plain")

        def do_POST(self):
            if not self._host_ok() or not secrets.compare_digest(
                    self.headers.get("X-Tidy-Token", ""), token):
                return self._json(403, {"error": "Not allowed."})
            on_activity()
            if self.path == "/api/open-settings":
                return self._json(200, {"opened": open_privacy_settings()})
            if self.path == "/api/quit":
                self._json(200, {"ok": True})
                return on_quit()
            route = ROUTES.get(self.path)
            if route is None:
                return self._json(404, {"error": "Not found."})
            try:
                length = int(self.headers.get("Content-Length") or 0)
                request = json.loads(self.rfile.read(length) or b"{}")
                if not isinstance(request, dict):
                    raise ValueError
            except ValueError:
                return self._json(400, {"error": "Bad request."})
            try:
                self._json(200, route(request))
            except ApiError as error:
                self._json(400, {"error": str(error)})
            except PermissionError as error:
                self._json(403, permission_help(error.filename))

    return Handler


def serve(open_browser: bool = True, port: int = 0) -> int:
    """Start the page, open it in the browser, and run until Done is pressed."""
    token = secrets.token_urlsafe(24)
    server = ThreadingHTTPServer(("127.0.0.1", port), None)
    port = server.server_address[1]
    allowed_hosts = [f"127.0.0.1:{port}", f"localhost:{port}"]

    idle = threading.Event()  # set on every request; a timer stops the server after a quiet spell

    def on_quit():
        threading.Thread(target=server.shutdown, daemon=True).start()

    server.RequestHandlerClass = make_handler(token, allowed_hosts, idle.set, on_quit)

    def watch_idle():
        while idle.wait(IDLE_MINUTES * 60):
            idle.clear()
        on_quit()

    threading.Thread(target=watch_idle, daemon=True).start()

    # The token goes after '#', which browsers never send to any server.
    url = f"http://127.0.0.1:{port}/#{token}"
    print(f"Tidy is open in your browser: {url}")
    print("Leave this running while you use it. Press Done on the page (or Ctrl+C here) to stop.")
    sys.stdout.flush()
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    print("Tidy has stopped.")
    return 0


def free_port() -> int:  # used by tests
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]
