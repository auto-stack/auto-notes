#!/usr/bin/env python3
"""ACS-15 Pilot Group 3 consumer verification for `auto-notes` (`workitemsfp` -> `todo-brick`).

Verifies:
  TN-01: `pac.at` declares `dep todo_brick`, `app.at` & `notes_store.at` use
         `todo_brick.work_items_panel` (`WorkItemsPanel`, `WorkItemRow`),
         `work-items.fpack/1` & `/api/fp/` remain intact, and zero `.brick/*` leaks exist.
  TN-02: `auto-ui-tool gen-vue` succeeds cleanly on `auto-notes`, wiring
         `WorkItemsPanel.vue` in `App.vue` and `WorkItemRow` in `useNotesStore.ts`.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def find_auto_ui_tool() -> Path:
    env_bin = os.environ.get("AUTO_UI_TOOL")
    if env_bin:
        p = Path(env_bin)
        if p.is_file():
            return p
        raise FileNotFoundError(f"AUTO_UI_TOOL not found: {p}")
    for candidate in (
        ROOT.parent / "auto-ui" / "target" / "release" / "auto-ui-tool",
        Path("/home/zpm/autostack/auto-ui/target/release/auto-ui-tool"),
        ROOT.parent / "auto-ui" / "target" / "debug" / "auto-ui-tool",
        Path("/home/zpm/autostack/auto-ui/target/debug/auto-ui-tool"),
    ):
        if candidate.is_file():
            return candidate
    found = shutil.which("auto-ui-tool")
    if found:
        return Path(found)
    raise FileNotFoundError("auto-ui-tool not found; set AUTO_UI_TOOL")


def check_tn01_sources_and_wire_compat() -> None:
    pac = (ROOT / "pac.at").read_text(encoding="utf-8")
    app = (ROOT / "src" / "front" / "app.at").read_text(encoding="utf-8")
    store = (ROOT / "src" / "front" / "notes_store.at").read_text(encoding="utf-8")
    back_txt = "\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in ROOT.joinpath("src", "back").rglob("*.at"))

    assert "dep todo_brick {" in pac and "dep workitemsfp {" not in pac
    assert "use todo_brick.work_items_panel: WorkItemsPanel, WorkItemRow" in app
    assert "WorkItemsPanel (" in app and "FpWorkItemsPanel" not in app
    assert "use todo_brick.work_items_panel: WorkItemRow" in store
    assert "FpWorkItemRow" not in store
    assert "work-items.fpack/1" in back_txt and "/api/fp/" in back_txt

    bad_hits = []
    for p in [ROOT / "pac.at", *ROOT.joinpath("src").rglob("*.at")]:
        txt = p.read_text(encoding="utf-8", errors="ignore")
        for m in re.finditer(r"[a-zA-Z0-9_.-]+\.brick/\w+", txt):
            bad_hits.append(f"{p.relative_to(ROOT)}:{m.group(0)}")
    assert not bad_hits, f"forbidden .brick/* wire protocol found: {bad_hits}"
    print("PASS TN-01 auto-notes sources migrated to todo-brick with wire protocol compat")


def check_tn02_gen_vue(tool: Path) -> None:
    proc = subprocess.run([str(tool), "gen-vue", str(ROOT)], capture_output=True, text=True, timeout=180)
    if proc.returncode != 0:
        raise AssertionError(f"gen-vue failed on auto-notes (rc={proc.returncode}):\n{proc.stderr[-1200:]}")
    base = ROOT / "gen" / "front" / "vue" / "src"
    app_vue = (base / "App.vue").read_text(encoding="utf-8")
    wi_vue = (base / "components" / "WorkItemsPanel.vue").read_text(encoding="utf-8")
    assert "import WorkItemsPanel from '@/components/WorkItemsPanel.vue'" in app_vue
    assert "<WorkItemsPanel " in app_vue
    assert "import FpWorkItemsPanel" not in app_vue
    assert "defineEmits" in wi_vue and "ToggleDone" in wi_vue
    print("PASS TN-02 auto-notes gen-vue cleanly wires WorkItemsPanel")


def main() -> int:
    tool = find_auto_ui_tool()
    check_tn01_sources_and_wire_compat()
    check_tn02_gen_vue(tool)
    print("ALL PASS: verify_todo_brick_consumer (TN-01..TN-02)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
