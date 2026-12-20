#!/usr/bin/env python3
"""A stale editor must not overwrite a newer note. Requires built, identified dev binaries.

`stale`: the HTTP service commits a newer revision while a generated editor session
holds an older draft. The editor's save is refused, the draft stays, the durable row
is unchanged, and Discard recovers the server text.
`lock`: a second SQLite connection holds the writer lock. The service refuses without
a receipt and commits the same request once the lock is released.
`revision`: the service refuses a new request that carries an outdated revision.
`attachment`: a Chinese-named text file uploads, then reads back unchanged after a restart.
No window, compiler, user profile, shared port or existing Notes directory.
"""
import argparse
import hashlib
import json
import sqlite3
import time
from contextlib import closing, contextmanager
from pathlib import Path

from verify_quick_card_assets import multipart
from verify_spark_editor import check_draft, durable, editor
from verify_spark_notes import TITLE, A, checked_binary, require, running, snapshot


OUTSIDE = "外部入口已改写这一版。"
LOCAL = "旧稿之上的本地修改。"
FINAL = "放弃旧稿后的新正文。"


def verify_refused(reply, code):
    require(reply["ok"] is False and reply["err_code"] == code and not reply["replayed"]
            and not reply["receipt"]["request_id"], f"expected {code} without receipt", reply)


def stale(server, binary, root):
    root.mkdir(mode=0o700, exist_ok=False)
    data = root / "指定目录"
    with running(server, root, data, "override", "service-1") as call:
        note = call("POST", "/api/notes", dict(request_id="spark-stale-new", title=TITLE, body=A, folder=""))
        require((note["id"], note["revision"], note["body"]) == (1, 1, A), "create", note)
    history = [A]
    durable(data, history)
    env = dict(HOME=str(root), XDG_DATA_HOME=str(root / "data"), LANG="C.UTF-8", NOTES_DATA_DIR=str(data))
    with editor(binary, root, env, "editor-1") as event:
        check_draft(event(), A, 1)
        with running(server, root, data, "override", "service-2") as call:
            rid = call("GET", "/api/request-id?prefix=spark-other")
            reply = call("PUT", "/api/notes/1/result",
                         dict(request_id=rid, expected_revision=1, title=TITLE, body=OUTSIDE))
            require(reply["ok"] is True and not reply["replayed"] and reply["doc"]["revision"] == 2,
                    "service did not advance the note", reply)
        history.append(OUTSIDE)
        newer = durable(data, history)
        check_draft(event("EditBody", LOCAL), LOCAL, 1, dirty=True)
        for _ in range(2):  # a retry of the refused save is not a new intent
            check_draft(event("SaveDraft"), LOCAL, 1, dirty=True, failed=True)
            require(snapshot(data) == newer, "stale draft replaced the newer revision")
        check_draft(event("DiscardDraft"), OUTSIDE, 2)
        require(snapshot(data) == newer, "discard changed the durable note")
        check_draft(event("EditBody", FINAL), FINAL, 2, dirty=True)
        check_draft(event("SaveDraft"), FINAL, 3)
        history.append(FINAL)
        final = durable(data, history)
    with editor(binary, root, env, "editor-2") as event:
        check_draft(event(), FINAL, 3)
    require(snapshot(data) == final, "reopen changed the durable note")
    require(list(root.rglob("inbox.db")) == [data / "inbox.db"], "unexpected additional database")


@contextmanager
def writer_lock(data):
    # Only taken on the fresh, private database made by this check.
    with closing(sqlite3.connect((data / "inbox.db").as_uri() + "?mode=rw", uri=True, timeout=0.1)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            yield
        finally:
            conn.rollback()


def lock(server, root):
    root.mkdir(mode=0o700, exist_ok=False)
    data = root / "指定目录"
    with running(server, root, data, "override", "service-1") as call:
        call("POST", "/api/notes", dict(request_id="spark-lock-new", title=TITLE, body=A, folder=""))
        before = snapshot(data)
        rid = call("GET", "/api/request-id?prefix=spark-lock")
        update = dict(request_id=rid, expected_revision=1, title=TITLE, body=OUTSIDE)
        path = "/api/notes/1/result"
        with writer_lock(data):
            started = time.monotonic()
            verify_refused(call("PUT", path, update), "second_writer")
            waited = time.monotonic() - started
            require(snapshot(data) == before, "refused write changed the note or receipt")
        reply = call("PUT", path, update)
        require(reply["ok"] is True and not reply["replayed"] and reply["receipt"]["request_id"] == rid
                and reply["receipt"]["revision"] == 2, "retry after the lock was released", reply)
        require(call("PUT", path, update)["replayed"] is True, "replay of the committed request")
        durable(data, [A, OUTSIDE])
        print(f"second_writer after {waited:.6f}s")


def revision(server, root):
    root.mkdir(mode=0o700, exist_ok=False)
    data = root / "指定目录"
    with running(server, root, data, "override", "service-1") as call:
        call("POST", "/api/notes", dict(request_id="spark-rev-new", title=TITLE, body=A, folder=""))
        call("PUT", "/api/notes/1/result", dict(request_id="spark-rev-2", expected_revision=1,
                                               title=TITLE, body=OUTSIDE))
        before = snapshot(data)
        stale_id = call("GET", "/api/request-id?prefix=spark-rev-stale")
        # A fresh request with an outdated revision is a different intent from a replay.
        verify_refused(call("PUT", "/api/notes/1/result",
                            dict(request_id=stale_id, expected_revision=1, title=TITLE, body=LOCAL)),
                       "revision_conflict")
        require(snapshot(data) == before, "stale revision was written")
        durable(data, [A, OUTSIDE])


def attachment(server, root):
    root.mkdir(mode=0o700, exist_ok=False)
    data = root / "指定目录"
    content = "青山.txt 的内容：第一行\n第二行 溪流。\n".encode()
    fields = dict(operation_id="spark-text", note_id="1", name="青山.txt", mime="text/plain",
                  kind="file", source="test")
    with running(server, root, data, "override", "service-1") as call:
        call("POST", "/api/notes", dict(request_id="spark-text-new", title=TITLE, body=A, folder=""))
        body, mime = multipart(fields, "file", fields["name"], content, fields["mime"])
        call("POST", "/api/assets/v1/upload", body, mime=mime, status=201)
        committed = snapshot(data)
    with running(server, root, data, "override", "service-2") as call:
        rows = call("POST", "/api/assets/v1/list", {"note_id": 1})
        require(len(rows) == 1 and rows[0]["sha256"] == hashlib.sha256(content).hexdigest()
                and rows[0]["name"] == fields["name"], "attachment identity", rows)
        require(call("GET", f"/api/assets/v1/{rows[0]['asset_id']}/raw", raw=True) == content,
                "attachment bytes after restart")
        notes, receipts = snapshot(data)
        assets = [r for r in receipts if r[2] == "asset_attach"]
        require(len(assets) == 1 and assets[0][:2] == ("ui-asset:spark-text", notes[0][0])
                and json.loads(assets[0][4])[0]["asset_id"] == rows[0]["asset_id"],
                "wrong attachment receipt", assets)
        # Attaching is its own receipt; the note row and its edit receipts keep their values.
        edits = lambda rows: [r for r in rows if r[2] != "asset_attach"]
        require(notes == committed[0] and edits(receipts) == edits(committed[1]),
                "attachment changed the note", (notes, committed[0]))


def main():
    start = time.monotonic()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True, choices=("stale", "lock", "revision", "attachment"))
    parser.add_argument("--server", required=True, type=Path)
    parser.add_argument("--server-sha256", required=True)
    parser.add_argument("--editor", type=Path)
    parser.add_argument("--editor-sha256")
    parser.add_argument("--out", required=True, type=Path, help="new directory under the plan scope")
    args = parser.parse_args()
    server = args.server.resolve(strict=True)
    checked_binary(server, args.server_sha256)
    if args.case == "stale":
        require(args.editor and args.editor_sha256, "the stale case needs the generated editor")
        binary = args.editor.resolve(strict=True)
        checked_binary(binary, args.editor_sha256)
        stale(server, binary, args.out.resolve())
    elif args.case == "lock":
        lock(server, args.out.resolve())
    elif args.case == "revision":
        revision(server, args.out.resolve())
    else:
        attachment(server, args.out.resolve())
    print(f"PASS {args.case} {time.monotonic() - start:.6f}s X11=NOT_RUN")


if __name__ == "__main__":
    main()
