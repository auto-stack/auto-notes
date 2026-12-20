#!/usr/bin/env python3
"""Spark Notes service check. Requires an already built, identified dev server.

No window, compiler, user profile, shared port or existing Notes directory.
See docs/guides/spark-notes.md for the separate native window checks.
"""
import argparse
import hashlib
import json
import os
import socket
import sqlite3
import subprocess
import time
from contextlib import closing, contextmanager
from http.client import HTTPConnection
from pathlib import Path

from verify_quick_card_assets import multipart

TITLE = "山中笔记"
A = "初稿：青山。"
B = "第二稿：青山与绿水。"
C = "第三稿：树影・溪流 '甲'\n重开后读回。"
PNG = Path(__file__).resolve().parents[1] / "fixtures/capture/valid-1x1.png"


def require(condition, reason, actual=None):
    if not condition:
        raise AssertionError(f"{reason}: {actual!r}")


def checked_binary(path, digest):
    with path.open("rb") as f:
        header = f.read(20)
        f.seek(0)
        actual = hashlib.file_digest(f, "sha256").hexdigest()
    require(header[:6] == b"\x7fELF\x02\x01" and header[18:20] == b"\xb7\x00",
            "expected AArch64 ELF", path)
    require(actual == digest, "binary SHA-256 mismatch", actual)


def decode(payload):
    value = json.loads(payload)
    # The public status and FeaturePack endpoints return JSON inside a string.
    if isinstance(value, str) and value.startswith("{"):
        return json.loads(value)
    return value


def verify_directory(status, data):
    require(status["loaded"] is True and status["data_dir"] == str(data),
            "unexpected Notes directory", status)


def verify_rejection(reply, expected):
    require(reply["ok"] is False and reply["err_code"] in expected
            and not reply["replayed"] and not reply["receipt"]["request_id"],
            "expected an explicit refusal without receipt", reply)


def verify_save(reply, request, revision, body, replay=False):
    doc, receipt = reply["doc"], reply["receipt"]
    require(reply["ok"] is True and reply["replayed"] is replay
            and (doc["legacy_id"], doc["body"], doc["revision"]) == (1, body, revision)
            and receipt["request_id"] == request and receipt["note_id"] == doc["note_id"]
            and receipt["revision"] == revision and receipt["status"] == "committed",
            "wrong document or receipt", reply)


def snapshot(data):
    db = data / "inbox.db"
    with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as conn:
        require(conn.execute("PRAGMA quick_check").fetchall() == [("ok",)], "database integrity")
        notes = conn.execute("SELECT note_id, legacy_id, revision, title, body FROM notes").fetchall()
        receipts = conn.execute(
            "SELECT request_id, note_id, kind, rev, doc_json FROM requests ORDER BY rev"
        ).fetchall()
    return notes, receipts


def verify_disk(data, history):
    notes, receipts = snapshot(data)
    require(len(notes) == 1, "expected exactly one note", notes)
    nid = notes[0][0]
    require(notes == [(nid, 1, len(history), TITLE, history[-1][1])], "wrong durable state", notes)
    receipts = [row for row in receipts if row[2] != "asset_attach"]
    require(len(receipts) == len(history), "receipt count", receipts)
    for rev, ((rid, body), row) in enumerate(zip(history, receipts), 1):
        expected = (rid, nid, "create" if rev == 1 else "update", rev)
        require(row[:4] == expected and json.loads(row[4])["body"] == body, "receipt history", row)


@contextmanager
def deny_writes(data):
    # Only called on the fresh, private directory made by this check.
    db = data / "inbox.db"
    modes = {p: p.stat().st_mode & 0o777 for p in (db, data)}
    try:
        for p, mode in modes.items():
            p.chmod(mode & ~0o222)
        require(not os.access(db, os.W_OK), "write denial ineffective (root?)")
        yield
    finally:
        for p, mode in modes.items():
            p.chmod(mode)


def edit(call, data):
    """Exercise the editor's real endpoints. Never infer a visible draft from a response."""
    create = dict(request_id="spark-new", title=TITLE, body=A, folder="")
    note = call("POST", "/api/notes", create)
    require((note["id"], note["revision"], note["body"]) == (1, 1, A), "create", note)
    history = [(create["request_id"], A)]
    verify_disk(data, history)
    todo = call("POST", "/api/fp/todo/query", {"note_id": 1})
    require(todo["ok"] is False and todo["err_code"] == "service_unreachable",
            "missing Todo service must be reported", todo)
    rid = call("GET", "/api/request-id?prefix=ui-edit")
    require(rid.startswith("ui-edit-"), "request id", rid)
    update = dict(request_id=rid, expected_revision=1, title=TITLE, body=B)
    path = "/api/notes/1/result"
    before = snapshot(data)
    with deny_writes(data):
        failed = call("PUT", path, update)
        verify_rejection(failed, {"storage_unwritable", "second_writer", "storage_unavailable"})
        require(snapshot(data) == before, "rejected write changed the note or receipt")
    verify_save(call("PUT", path, update), rid, 2, B)
    history.append((rid, B))
    verify_disk(data, history)
    verify_save(call("PUT", path, update), rid, 2, B, replay=True)
    verify_rejection(call("PUT", path, dict(update, body=C)), {"request_conflict"})
    verify_disk(data, history)
    next_id = call("GET", "/api/request-id?prefix=ui-edit")
    require(next_id.startswith("ui-edit-") and next_id != rid, "stale request id", next_id)
    update.update(request_id=next_id, body=C, expected_revision=2)
    verify_save(call("PUT", path, update), next_id, 3, C)
    history.append((next_id, C))
    verify_disk(data, history)
    print(json.dumps(dict(refused=failed["err_code"], history=history), ensure_ascii=False))
    return history


def reopen(call, data, history):
    reply = call("GET", "/api/notes/1/result")
    doc = reply["doc"]
    require(reply["ok"] is True and (doc["legacy_id"], doc["revision"], doc["body"]) == (1, 3, C),
            "restart did not recover the last edit", reply)
    rows = call("GET", "/api/notes/search?query=%E6%BA%AA%E6%B5%81")
    require([(row["id"], row["body"]) for row in rows] == [(1, C)], "search after restart", rows)
    verify_disk(data, history)


def owns_listener(pid, port):
    """Linux listener ownership, before sending any product data."""
    inodes = set()
    for fd in Path(f"/proc/{pid}/fd").glob("*"):
        try:
            inodes.add(os.readlink(fd))
        except FileNotFoundError:
            continue
    for row in Path("/proc/net/tcp").read_text().splitlines()[1:]:
        parts = row.split()
        if (parts[1] == f"0100007F:{port:04X}" and parts[3] == "0A"
                and f"socket:[{parts[9]}]" in inodes):
            return True
    return False


def request(port, method, path, body=None, *, mime="application/json", status=200, raw=False):
    if body is not None and not isinstance(body, bytes):
        body = json.dumps(body, ensure_ascii=False).encode()
    with closing(HTTPConnection("127.0.0.1", port, timeout=7)) as conn:
        conn.request(method, path, body, {"Content-Type": mime})
        res = conn.getresponse()
        payload = res.read()
        require(res.status == status, f"{method} {path} HTTP {res.status}", payload[:300])
        return payload if raw else decode(payload)


@contextmanager
def running(binary, root, data, mode, generation, env_extra=None):
    with socket.socket() as todo, (root / f"service-{generation}.log").open("xb") as log:
        # Bound, never listening. Keeps the missing Todo control off other people's ports.
        todo.bind(("127.0.0.1", 0))
        with socket.socket() as choice:
            choice.bind(("127.0.0.1", 0))
            port = choice.getsockname()[1]
        env = dict(HOME=str(root), XDG_DATA_HOME=str(root / "data"), LANG="C.UTF-8",
                   AUTO_HTTP_PORT=str(port), WORK_ITEMS_FP_CRED="synthetic",
                   WORK_ITEMS_DAEMON=f"http://127.0.0.1:{todo.getsockname()[1]}")
        if mode == "override":
            env["NOTES_DATA_DIR"] = str(data)
        env.update(env_extra or {})
        proc = subprocess.Popen([binary], cwd=root, env=env, stdin=subprocess.DEVNULL,
                                stdout=log, stderr=subprocess.STDOUT)
        try:
            deadline = time.monotonic() + 3
            while not owns_listener(proc.pid, port):
                require(proc.poll() is None and time.monotonic() < deadline, "listener unavailable", log.name)
                time.sleep(0.02)

            def call(*args, **kwargs):
                require(proc.poll() is None, "service exited")
                return request(port, *args, **kwargs)

            health = call("GET", "/api/health")
            require(health == {"status": "ok", "interface": "notes.fpack/1"}, "health", health)
            verify_directory(call("GET", "/api/v1/status"), data)
            print(f"generation={generation} pid={proc.pid} port={port} dir={data}")
            yield call
            require(proc.poll() is None, "service terminated during test")
        finally:
            if proc.poll() is None:
                proc.terminate()
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                raise
            with socket.socket() as probe:
                probe.settimeout(0.3)
                require(probe.connect_ex(("127.0.0.1", port)) != 0, "listener remained", port)
            print(f"reaped={proc.pid} status={proc.returncode}")


def exercise(binary, root, mode):
    root.mkdir(mode=0o700, exist_ok=False)
    data = root / ("指定目录" if mode == "override" else "data/auto-notes/data")
    content = PNG.read_bytes()
    with running(binary, root, data, mode, 1) as call:
        history = edit(call, data)
        fields = dict(operation_id="spark-picture", note_id="1", name="图片.png",
                      mime="image/png", kind="image", source="test")
        body, mime = multipart(fields, "file", fields["name"], content, fields["mime"])
        call("POST", "/api/assets/v1/upload", body, mime=mime, status=201)
        bad = call("POST", "/api/assets/v1/import",
                   dict(fields, operation_id="bad-name", name="bad/name.png", path=str(PNG)))
        require(bad["err_code"] == "invalid_request", "invalid asset name accepted", bad)
    with running(binary, root, data, mode, 2) as call:
        reopen(call, data, history)
        rows = call("POST", "/api/assets/v1/list", {"note_id": 1})
        require(len(rows) == 1 and rows[0]["sha256"] == hashlib.sha256(content).hexdigest(),
                "attachment identity", rows)
        raw = call("GET", f"/api/assets/v1/{rows[0]['asset_id']}/raw", raw=True)
        require(raw == content, "attachment bytes after restart")
        notes, receipts = snapshot(data)
        assets = [r for r in receipts if r[2] == "asset_attach"]
        require(len(assets) == 1 and assets[0][:2] == ("ui-asset:spark-picture", notes[0][0])
                and json.loads(assets[0][4])[0]["asset_id"] == rows[0]["asset_id"],
                "wrong attachment receipt", assets)
    require(list(root.rglob("inbox.db")) == [data / "inbox.db"], "unexpected additional database")
    verify_disk(data, history)


def main():
    start = time.monotonic()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server", required=True, type=Path)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--out", required=True, type=Path, help="new directory under the plan scope")
    parser.add_argument("--mode", required=True, choices=("override", "xdg"))
    args = parser.parse_args()
    server = args.server.resolve(strict=True)
    checked_binary(server, args.sha256)
    exercise(server, args.out.resolve(), args.mode)
    print(f"PASS service/{args.mode} {time.monotonic()-start:.6f}s X11=NOT_RUN")


if __name__ == "__main__":
    main()
