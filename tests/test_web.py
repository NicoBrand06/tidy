"""The browser version (`tidy web`): its actions, and the server's safety checks.

Everything runs on a fake home folder in a temp directory.
"""

import http.client
import json
import threading

import pytest

import tidy.web as web
from tidy.web import ApiError, api_folders, api_plan, api_run, api_undo


@pytest.fixture
def home(tmp_path, monkeypatch):
    home = tmp_path / "home"
    downloads = home / "Downloads"
    downloads.mkdir(parents=True)
    for name in ["Lecture 3.pdf", "Resume.pdf", "Resume (1).pdf", "song.mp3", "weird.xyz"]:
        (downloads / name).write_text("same" if "Resume" in name else "fake " + name)
    monkeypatch.setenv("HOME", str(home))
    return home


def everything_as_planned(plan):
    return {f["name"]: f["dest"] for f in plan["files"]}


# --- What the page can do ---

def test_folders_lists_only_what_exists_plus_practice(home):
    names = [f["name"] for f in api_folders({})["folders"]]
    assert names[0] == "Downloads" and "Desktop" not in names
    assert names[-1].startswith("Practice folder")


def test_plan_moves_nothing(home):
    before = sorted(p.name for p in (home / "Downloads").iterdir())
    plan = api_plan({"folder": str(home / "Downloads")})
    assert everything_as_planned(plan)["song.mp3"] == "Audio"
    assert everything_as_planned(plan)["Resume (1).pdf"] == "_to_delete/duplicates"
    assert sorted(p.name for p in (home / "Downloads").iterdir()) == before


def test_duplicates_setting_off(home):
    plan = api_plan({"folder": str(home / "Downloads"), "duplicates": False})
    assert everything_as_planned(plan)["Resume (1).pdf"] == "Career/Resumes"


def test_tidy_up_with_corrections_then_undo(home):
    downloads = home / "Downloads"
    choices = everything_as_planned(api_plan({"folder": str(downloads)}))
    choices["weird.xyz"] = "Stuff/Odd"   # a new folder
    choices["Lecture 3.pdf"] = None      # leave it where it is

    result = api_run({"folder": str(downloads), "files": choices})
    assert result["moved"] == 4
    assert (downloads / "Stuff" / "Odd" / "weird.xyz").exists()
    assert (downloads / "Lecture 3.pdf").exists()
    assert (downloads / "_to_delete" / "duplicates" / "Resume (1).pdf").exists()

    assert api_undo({"folder": str(downloads)})["restored"] == 4
    assert (downloads / "weird.xyz").exists() and (downloads / "Resume (1).pdf").exists()


def test_files_that_arrive_after_the_preview_stay_put(home):
    downloads = home / "Downloads"
    choices = everything_as_planned(api_plan({"folder": str(downloads)}))
    (downloads / "new-download.pdf").write_text("arrived late")
    api_run({"folder": str(downloads), "files": choices})
    assert (downloads / "new-download.pdf").exists()


def test_folder_names_cant_escape(home):
    downloads = home / "Downloads"
    choices = everything_as_planned(api_plan({"folder": str(downloads)}))
    choices["weird.xyz"] = "../../Elsewhere"
    with pytest.raises(ApiError, match="must be a folder inside"):
        api_run({"folder": str(downloads), "files": choices})
    assert (downloads / "weird.xyz").exists()


def test_practice_folder_is_made_on_first_preview(home):
    plan = api_plan({"folder": str(home / "tidy-demo")})
    assert len(plan["files"]) == 20


def test_friendly_errors(home):
    with pytest.raises(ApiError, match="Pick a folder"):
        api_plan({})
    with pytest.raises(ApiError, match="Can't find"):
        api_plan({"folder": str(home / "nope")})
    with pytest.raises(ApiError, match="nothing to undo"):
        api_undo({"folder": str(home / "Downloads")})


# --- The server's safety checks ---

@pytest.fixture
def server(home):
    token = "test-token"
    srv = web.ThreadingHTTPServer(("127.0.0.1", 0), None)
    port = srv.server_address[1]
    srv.RequestHandlerClass = web.make_handler(
        token, [f"127.0.0.1:{port}"], lambda: None, lambda: None)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    yield port, token
    srv.shutdown()
    srv.server_close()


def post(port, path, body, headers):
    conn = http.client.HTTPConnection("127.0.0.1", port)
    conn.request("POST", path, json.dumps(body), headers)
    response = conn.getresponse()
    return response.status, json.loads(response.read() or b"{}")


def test_page_is_served(server):
    port, _ = server
    conn = http.client.HTTPConnection("127.0.0.1", port)
    conn.request("GET", "/")
    response = conn.getresponse()
    assert response.status == 200 and b"Tidy up" in response.read()


def test_requests_without_the_token_are_refused(server, home):
    port, _ = server
    status, _ = post(port, "/api/folders", {}, {})
    assert status == 403
    status, _ = post(port, "/api/folders", {}, {"X-Tidy-Token": "guess"})
    assert status == 403


def test_requests_for_another_host_are_refused(server):
    port, token = server
    status, _ = post(port, "/api/folders", {}, {"X-Tidy-Token": token, "Host": "evil.example"})
    assert status == 403


def test_good_request_works_and_errors_are_friendly(server, home):
    port, token = server
    status, data = post(port, "/api/folders", {}, {"X-Tidy-Token": token})
    assert status == 200 and data["folders"][0]["name"] == "Downloads"
    status, data = post(port, "/api/plan", {"folder": str(home / "nope")}, {"X-Tidy-Token": token})
    assert status == 400 and "Can't find" in data["error"]


def test_mac_blocking_a_folder_gives_one_click_help(server, home, monkeypatch):
    port, token = server

    def blocked(*args, **kwargs):
        raise PermissionError(1, "Operation not permitted", str(home / "Downloads"))

    monkeypatch.setattr(web, "build_plan", blocked)
    status, data = post(port, "/api/plan", {"folder": str(home / "Downloads")}, {"X-Tidy-Token": token})
    assert status == 403 and data["permission"] is True
    assert "Downloads" in data["error"] and any("Terminal" in step for step in data["steps"])


def test_open_settings_needs_the_token(server):
    port, _ = server
    status, _ = post(port, "/api/open-settings", {}, {})
    assert status == 403
