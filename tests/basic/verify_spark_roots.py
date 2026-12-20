#!/usr/bin/env python3
"""Which database each configuration of the data root really opens.

Three private roots live side by side under one isolated HOME: the development
XDG default (auto-notes/data), the launcher-injected leaf (autoos/notes) and an
explicit directory. Each holds a different note. A configuration must open exactly
its own root and leave the other databases byte-identical.
No window, compiler, user profile, shared port or existing Notes directory.
"""
import argparse
import hashlib
import time
from pathlib import Path

from verify_spark_notes import TITLE, checked_binary, require, running


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def exercise(server, root):
    root.mkdir(mode=0o700, exist_ok=False)
    xdg = root / "data"
    override = root / "指定目录"
    roots = {"dev": xdg / "auto-notes/data", "os": xdg / "autoos/notes", "user": override}
    bodies = {"dev": "开发默认目录的旧数据。", "os": "启动器注入目录的数据。", "user": "显式目录的数据。"}
    for index, (name, data) in enumerate(roots.items(), 1):
        with running(server, root, data, "override", f"seed-{name}") as call:
            note = call("POST", "/api/notes", dict(request_id=f"spark-root-{name}", title=TITLE,
                                                  body=bodies[name], folder=""))
            require((note["id"], note["revision"]) == (1, 1), "seed", note)
    before = {name: digest(data / "inbox.db") for name, data in roots.items()}

    appdata = root / "roaming/auto-notes/data"
    # label, expected root, variables on top of the isolated HOME and XDG_DATA_HOME
    cases = [
        ("xdg-default", "dev", {}),
        ("explicit", "user", {"NOTES_DATA_DIR": str(override)}),
        # The OS launcher injects its own directory unless a non-empty override is set.
        ("os-leaf", "os", {"NOTES_DATA_DIR": str(roots["os"])}),
        ("empty-override", "dev", {"NOTES_DATA_DIR": ""}),
        ("appdata", "appdata", {"APPDATA": str(root / "roaming")}),
    ]
    for label, expected, extra in cases:
        target = appdata if expected == "appdata" else roots[expected]
        with running(server, root, target, "xdg", label, extra) as call:
            status = call("GET", "/api/v1/status")
            notes = call("GET", "/api/notes")
            opened = Path(status["data_dir"])
            if expected == "appdata":
                # A pre-existing root is never picked up from the other variables.
                require(notes == [], f"{label}: a pre-existing database was reused", notes)
            else:
                require([n["body"] for n in notes] == [bodies[expected]], f"{label}: wrong note", notes)
        for name, data in roots.items():
            require(digest(data / "inbox.db") == before[name], f"{label}: {name} database changed")
        print(f"{label}: {opened}")
    require(sorted(str(p) for p in root.rglob("inbox.db"))
            == sorted(str(p / "inbox.db") for p in (*roots.values(), appdata)),
            "unexpected additional database")


def main():
    start = time.monotonic()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server", required=True, type=Path)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--out", required=True, type=Path, help="new directory under the plan scope")
    args = parser.parse_args()
    server = args.server.resolve(strict=True)
    checked_binary(server, args.sha256)
    exercise(server, args.out.resolve())
    print(f"PASS roots {time.monotonic() - start:.6f}s X11=NOT_RUN")


if __name__ == "__main__":
    main()
