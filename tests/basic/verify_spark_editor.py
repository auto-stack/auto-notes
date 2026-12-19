#!/usr/bin/env python3
"""Exercise the generated Notes editor and store in two fresh processes, without X11."""
import argparse
import json
import socket
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path

from verify_spark_notes import A, B, C, TITLE, checked_binary, deny_writes, require, snapshot


def check_draft(state, body, revision, *, dirty=False, failed=False):
    expected = dict(id=1, title=TITLE, body=body, revision=revision, count=1,
                    dirty=dirty, conflict=failed)
    require(all(state.get(k) == v for k, v in expected.items()), "editor state", state)


def durable(data, bodies):
    notes, receipts = snapshot(data)
    require(len(notes) == 1 and notes[0][1:] == (1, len(bodies), TITLE, bodies[-1]),
            "committed row", notes)
    require(len({r[0] for r in receipts if r[0]}) == len(receipts) == len(bodies),
            "expected one distinct request per commit", receipts)
    for rev, (body, row) in enumerate(zip(bodies, receipts), 1):
        require(row[1:4] == (notes[0][0], "create" if rev == 1 else "update", rev)
                and json.loads(row[4])["body"] == body, "durable edit history", row)
    return notes, receipts


@contextmanager
def editor(binary, root, env, generation):
    reader, writer = socket.socketpair()
    with reader, writer, reader.makefile("r", encoding="utf-8") as observations, (
        root / f"editor-{generation}.log"
    ).open("x", encoding="utf-8") as log:
        reader.settimeout(3)
        child = subprocess.Popen([binary], cwd=root, env=env, text=True, encoding="utf-8",
                                 stdin=subprocess.PIPE, stdout=writer, stderr=log)
        writer.close()
        try:
            def event(name=None, value=None):
                if name:
                    child.stdin.write(json.dumps([name, value]) + "\n")
                    child.stdin.flush()
                for line in observations:
                    log.write(line)
                    if line.startswith("NOTES_OBS "):
                        return json.loads(line.removeprefix("NOTES_OBS "))
                raise AssertionError(f"missing editor response for {name}, see {log.name}")

            print(f"generation={generation} pid={child.pid}")
            yield event
        finally:
            child.stdin.close()
            try:
                require(child.wait(timeout=2) == 0, "editor failure", child.returncode)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()
                raise


def exercise(binary, root, mode):
    root.mkdir(mode=0o700, exist_ok=False)
    env = dict(HOME=str(root), XDG_DATA_HOME=str(root / "data"), LANG="C.UTF-8")
    data = root / "data/auto-notes/data"
    if mode == "override":
        data = root / "指定目录"
        env["NOTES_DATA_DIR"] = str(data)
    with editor(binary, root, env, 1) as event:
        require(event()["count"] == 0, "nonempty profile")
        event("NewNote")
        event("EditTitle", TITLE)
        check_draft(event("EditBody", A), A, 1, dirty=True)
        check_draft(event("SaveDraft"), A, 2)
        before = durable(data, ["", A])
        check_draft(event("EditBody", B), B, 2, dirty=True)
        with deny_writes(data):
            check_draft(event("SaveDraft"), B, 2, dirty=True, failed=True)
            require(snapshot(data) == before, "failed save changed durable state")
        check_draft(event("SaveDraft"), B, 3)
        durable(data, ["", A, B])
        check_draft(event("EditBody", C), C, 3, dirty=True)
        check_draft(event("SaveDraft"), C, 4)
        after = durable(data, ["", A, B, C])
    with editor(binary, root, env, 2) as event:
        check_draft(event(), C, 4)
        state = event("SetSearch", "溪流")
        require(state["search"] == "溪流", "search not applied", state)
        check_draft(state, C, 4)
    require(snapshot(data) == after, "reopen changed durable state")
    require(list(root.rglob("inbox.db")) == [data / "inbox.db"], "unexpected additional database")


def main():
    start = time.monotonic()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--editor", required=True, type=Path)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--mode", required=True, choices=("override", "xdg"))
    args = parser.parse_args()
    binary = args.editor.resolve(strict=True)
    checked_binary(binary, args.sha256)
    exercise(binary, args.out.resolve(), args.mode)
    print(f"PASS editor/{args.mode} {time.monotonic()-start:.6f}s X11=NOT_RUN")


if __name__ == "__main__":
    main()
