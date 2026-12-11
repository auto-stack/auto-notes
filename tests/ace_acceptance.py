"""ACE acceptance tests for `auto-notes` (`D:/autostack/auto-notes`).

Exercises the real `auto-ui-tool --internal-vm-exec-ace` package lane
(merged in-process backend, zero TCP) for `AC-A15`:
1. Edit / Save / Search / Reopen + 2-instance isolation on `NOTES_DATA_DIR`
2. Bad write preserves prior persisted note (`坏写保旧`)
3. Phase-1 legacy JSON tree (`manifest.json` + `notes/n-1.json`) upgrade &
   readability (`旧便笺可读`)
4. Negative `AUTO_UI_ENGINE=vm` refusal
"""

from __future__ import annotations

import json
import os
import pathlib
import sqlite3
import stat
import subprocess
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
APP_ENTRY = REPO_ROOT / "src" / "front" / "app.at"
DEFAULT_TOOL = pathlib.Path(
    r"D:\autostack\plan-artifacts\plan-064\auto-os\build\debug\auto-ui-tool.exe"
)


def resolve_tool_bin() -> pathlib.Path:
    env_bin = os.environ.get("AUTO_UI_ACE_BIN") or os.environ.get("AUTO_UI_TOOL_BIN")
    if env_bin:
        p = pathlib.Path(env_bin)
        if not p.is_file():
            raise FileNotFoundError(f"AUTO_UI_TOOL_BIN not found: {p}")
        return p
    if DEFAULT_TOOL.is_file():
        return DEFAULT_TOOL
    raise FileNotFoundError(
        f"auto-ui-tool.exe not found at {DEFAULT_TOOL}; set AUTO_UI_TOOL_BIN"
    )


def package_states(ev: dict, instance: int = 0) -> dict:
    sessions = ev.get("sessions") or []
    if not sessions:
        raise AssertionError("evidence missing sessions")
    st = sessions[0].get("package_states") or []
    if instance >= len(st):
        raise AssertionError(f"missing package_states[{instance}] (len={len(st)})")
    return dict(st[instance])


def run_ace_notes(
    data_dir: pathlib.Path,
    *,
    engine: str = "ace",
    script: str = "",
    hold_ms: int = 10000,
    min_frames: int = 3,
    instances: int = 1,
) -> tuple[subprocess.CompletedProcess[str], dict | None]:
    tool = resolve_tool_bin()
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tf:
        ev_path = pathlib.Path(tf.name)
    try:
        env = os.environ.copy()
        env["NOTES_DATA_DIR"] = str(data_dir)
        env["AUTO_UI_ENGINE"] = engine
        env["AUTO_UI_HOLD_MS"] = str(hold_ms)
        env["AUTO_UI_MIN_FRAMES"] = str(min_frames)
        env["AUTO_UI_EVIDENCE_PATH"] = str(ev_path)
        env["AUTO_UI_INSTANCES"] = str(instances)
        if script:
            env["AUTO_UI_SCRIPT"] = script
        else:
            env.pop("AUTO_UI_SCRIPT", None)

        proc = subprocess.run(
            [str(tool), "--internal-vm-exec-ace", str(APP_ENTRY)],
            cwd=str(REPO_ROOT),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            # Includes strict backend generation and Cargo before the window
            # starts its separate AUTO_UI_HOLD_MS interaction deadline.
            timeout=360,
        )
        ev = None
        if ev_path.is_file() and ev_path.stat().st_size > 0:
            ev = json.loads(ev_path.read_text(encoding="utf-8"))
        return proc, ev
    finally:
        ev_path.unlink(missing_ok=True)


class AutoNotesAceAcceptanceTest(unittest.TestCase):
    def test_edit_save_search_reopen_and_bad_write_preserves(self) -> None:
        with tempfile.TemporaryDirectory(prefix="auto_notes_ace_") as tmp:
            data_dir = pathlib.Path(tmp) / "data"
            data_dir.mkdir(parents=True, exist_ok=True)

            # 1. Create, edit title & body, and explicitly save
            proc1, ev1 = run_ace_notes(
                data_dir,
                script=(
                    "10:await-click:0:NewNote,"
                    "10:await-type:0:EditTitle:Shopping List,"
                    "10:await-type:0:EditBody:Buy milk,"
                    "10:await-click:0:SaveDraft"
                ),
                hold_ms=15000,
            )
            combined1 = proc1.stdout + "\n" + proc1.stderr
            self.assertEqual(proc1.returncode, 0, f"Run 1 failed:\n{combined1}")
            self.assertNotIn("VM_SESSION_FATAL", combined1)
            self.assertIsNotNone(ev1)
            assert ev1 is not None
            self.assertEqual(ev1.get("engine"), "package")
            self.assertGreaterEqual(int(ev1.get("frames_rendered") or 0), 3)
            self.assertEqual(ev1.get("errors"), [])
            st1 = package_states(ev1)
            self.assertEqual(st1.get("st_draft_title"), "Shopping List")
            self.assertEqual(st1.get("st_draft_body"), "Buy milk")
            self.assertIs(st1.get("st_dirty"), False, f"state={st1}\n{combined1}")
            self.assertEqual(st1.get("st_action_error"), "")
            self.assertIs(st1.get("st_conflict"), False)

            db_path = data_dir / "inbox.db"
            self.assertTrue(db_path.is_file(), "inbox.db should exist after save")

            # 2. Reopen same NOTES_DATA_DIR with 2 instances and search "milk" on instance 0
            proc2, ev2 = run_ace_notes(
                data_dir,
                script="40:await-type:0:SearchChanged:milk",
                hold_ms=10000,
                instances=2,
            )
            combined2 = proc2.stdout + "\n" + proc2.stderr
            self.assertEqual(proc2.returncode, 0, f"Run 2 failed:\n{combined2}")
            self.assertIsNotNone(ev2)
            assert ev2 is not None
            self.assertEqual(ev2.get("engine"), "package")
            self.assertEqual(ev2.get("errors"), [])
            st2_0 = package_states(ev2, 0)
            st2_1 = package_states(ev2, 1)
            self.assertEqual(st2_0.get("st_draft_title"), "Shopping List", combined2)
            self.assertEqual(st2_0.get("st_draft_body"), "Buy milk", combined2)
            self.assertEqual(st2_0.get("st_search"), "milk")
            self.assertEqual(st2_1.get("st_draft_title"), "Shopping List", combined2)
            self.assertEqual(st2_1.get("st_draft_body"), "Buy milk", combined2)
            self.assertEqual(st2_1.get("st_search"), "")

            # 3. Bad write (read-only DB) must fail cleanly and preserve prior note
            os.chmod(db_path, stat.S_IREAD)
            try:
                proc3, ev3 = run_ace_notes(
                    data_dir,
                    script="40:await-type:0:EditTitle:CORRUPTED_TITLE,40:await-click:0:SaveDraft",
                    hold_ms=10000,
                )
                combined3 = proc3.stdout + "\n" + proc3.stderr
                self.assertEqual(proc3.returncode, 0, f"Run 3 failed:\n{combined3}")
                self.assertIsNotNone(ev3)
                assert ev3 is not None
                self.assertEqual(ev3.get("engine"), "package")
                self.assertTrue(
                    any(
                        event.get("msg") == "SaveDraft" and event.get("terminal") == "Ok"
                        for event in ev3.get("package_events", [])
                    ),
                    f"SaveDraft did not finish: {ev3.get('package_events')}",
                )
                st3 = package_states(ev3)
                self.assertTrue(
                    bool(st3.get("st_conflict")) or bool(st3.get("st_action_error")),
                    f"expected failed write to report a conflict or error: {st3}",
                )
            finally:
                os.chmod(db_path, stat.S_IREAD | stat.S_IWRITE)

            conn = sqlite3.connect(str(db_path))
            try:
                rows = conn.execute(
                    "SELECT title, body FROM notes WHERE state='active'"
                ).fetchall()
            finally:
                conn.close()
            self.assertEqual(rows, [("Shopping List", "Buy milk")])

    def test_legacy_note_readable(self) -> None:
        with tempfile.TemporaryDirectory(prefix="auto_notes_legacy_") as tmp:
            data_dir = pathlib.Path(tmp) / "data"
            notes_dir = data_dir / "notes"
            notes_dir.mkdir(parents=True, exist_ok=True)
            (data_dir / "manifest.json").write_text(
                json.dumps(
                    {
                        "counter": 1,
                        "entries": [
                            {
                                "file": "n-1.json",
                                "note_id": "n-1",
                                "legacy_id": 1,
                                "revision": 1,
                                "tags": ["home"],
                                "pinned": False,
                                "state": "active",
                                "folder": "Inbox",
                                "seq": 1,
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            (notes_dir / "n-1.json").write_text(
                json.dumps(
                    {
                        "note_id": "n-1",
                        "legacy_id": 1,
                        "revision": 1,
                        "title": "Legacy Welcome",
                        "blocks": [{"text": "From legacy JSON tree"}],
                        "tags": ["home"],
                        "color": "",
                        "pinned": False,
                        "state": "active",
                        "folder": "Inbox",
                        "created_at": "2026-10-01T00:00:00Z",
                        "updated_at": "2026-10-01T00:00:00Z",
                    }
                ),
                encoding="utf-8",
            )

            proc, ev = run_ace_notes(data_dir, hold_ms=8000, instances=1)
            combined = proc.stdout + "\n" + proc.stderr
            self.assertEqual(proc.returncode, 0, f"Legacy run failed:\n{combined}")
            self.assertNotIn("VM_SESSION_FATAL", combined)
            self.assertIsNotNone(ev)
            assert ev is not None
            self.assertEqual(ev.get("engine"), "package")
            self.assertGreaterEqual(int(ev.get("frames_rendered") or 0), 3)
            self.assertEqual(ev.get("errors"), [])
            self.assertTrue(
                (data_dir / "legacy-backup" / "manifest.json").is_file(),
                f"expected legacy-backup/manifest.json\n{combined}",
            )
            st = package_states(ev, 0)
            self.assertEqual(st.get("st_draft_title"), "Legacy Welcome", f"state={st}\n{combined}")
            self.assertEqual(st.get("st_draft_body"), "From legacy JSON tree", f"state={st}\n{combined}")

    def test_vm_engine_refused_by_ace_lane(self) -> None:
        with tempfile.TemporaryDirectory(prefix="auto_notes_vm_refusal_") as tmp:
            data_dir = pathlib.Path(tmp) / "data"
            data_dir.mkdir(parents=True, exist_ok=True)
            proc, _ = run_ace_notes(data_dir, engine="vm", hold_ms=8000)
            combined = proc.stdout + "\n" + proc.stderr
            self.assertNotEqual(
                proc.returncode,
                0,
                f"AUTO_UI_ENGINE=vm must be refused:\n{combined}",
            )


if __name__ == "__main__":
    unittest.main()
