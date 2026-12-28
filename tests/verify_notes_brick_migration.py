#!/usr/bin/env python3
"""ACS-15 Pilot Group 1 verification for `auto-notes` (`notesfp` -> `notes-brick`).

Verifies:
  NB-01: Manifests (`pac.at`, `package.at`), thin `FpNoteEditor` alias wrapper,
         preserved `notes.fpack/1` & `/api/fp/`, zero `.brick/1` wire leaks.
  NB-02: Structural 1:1 parity across all 12 pure host functions between
         canonical `note_host.at` (`note_*`) and legacy `fp_host.at` (`fp_*`),
         preserving `"fp:"` and `"fpdraft|"` wire/storage prefixes.
  NB-03: `auto-notes` itself generates Vue cleanly (`NoteEditor.vue`,
         `FpNoteEditor.vue`, `NotesWidget.vue`, `App.vue`, `useNotesStore.ts`).
  NB-04: Synthetic canonical consumer (`dep notes-brick`, `NoteEditor`,
         `note_host`) passes `gen-vue` (and headless Weston ACE when available).
  NB-05: Synthetic legacy consumer (`dep notesfp`, `FpNoteEditor`, `fp_host`)
         passes `gen-vue` with zero missing symbols (and headless Weston ACE
         when available), proving zero breaking changes for unmigrated hosts.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPONENTS = ROOT / "src" / "front" / "components"


def find_auto_ui_tool() -> Path:
    env_bin = os.environ.get("AUTO_UI_TOOL")
    if env_bin:
        p = Path(env_bin)
        if p.is_file():
            return p
        raise FileNotFoundError(f"AUTO_UI_TOOL not found: {p}")
    for candidate in (
        ROOT.parent / "auto-ui" / "target" / "debug" / "auto-ui-tool",
        Path("/home/zpm/autostack/auto-ui/target/debug/auto-ui-tool"),
        Path("/home/zpm/autostack/auto-ui/target/release/auto-ui-tool"),
    ):
        if candidate.is_file():
            return candidate
    found = shutil.which("auto-ui-tool")
    if found:
        return Path(found)
    raise FileNotFoundError("auto-ui-tool not found; set AUTO_UI_TOOL")


def extract_fn_body(src: str, fn_name: str) -> str:
    m = re.search(rf"(?:pub\s+)?fn\s+{re.escape(fn_name)}\s*\(([^)]*)\)\s*([a-zA-Z0-9_]+)\s*\{{", src)
    if not m:
        raise AssertionError(f"function {fn_name} not found")
    brace_start = m.end() - 1
    depth = 0
    for idx in range(brace_start, len(src)):
        ch = src[idx]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                sig = f"({m.group(1)}) -> {m.group(2)}"
                return sig + "\n" + src[brace_start : idx + 1]
    raise AssertionError(f"unbalanced braces in {fn_name}")


def strip_comments_and_ws(code: str) -> str:
    lines = []
    for line in code.splitlines():
        line = re.sub(r"//.*", "", line).strip()
        if line:
            lines.append(line)
    return "\n".join(lines)


def check_nb01_manifests_and_wire_safety() -> None:
    pac = (COMPONENTS / "pac.at").read_text(encoding="utf-8")
    pkg = (COMPONENTS / "package.at").read_text(encoding="utf-8")
    fp_ed = (COMPONENTS / "fp_editor.at").read_text(encoding="utf-8")
    note_ed = (COMPONENTS / "note_editor.at").read_text(encoding="utf-8")

    assert 'name: "notes-brick"' in pac, "components/pac.at must declare name: notes-brick"
    assert 'version: "0.3.0"' in pac, "components/pac.at must bump to 0.3.0"
    assert 'name: "notes-brick"' in pkg, "components/package.at must declare name: notes-brick"
    assert 'version: "0.3.0"' in pkg, "components/package.at must bump to 0.3.0"
    assert "use note_editor: NoteEditor" in fp_ed, "fp_editor.at must wrap canonical NoteEditor"
    assert "widget FpNoteEditor" in fp_ed and "NoteEditor (" in fp_ed
    assert "textarea" not in fp_ed, "fp_editor.at must not duplicate editor template"
    assert "widget NoteEditor" in note_ed and "use note_host: note_preview_text" in note_ed

    # Zero forbidden `.brick/1` wire protocols across src/ and pac.at
    bad_hits = []
    for p in [ROOT / "pac.at", *ROOT.joinpath("src").rglob("*.at")]:
        txt = p.read_text(encoding="utf-8")
        for m in re.finditer(r"[a-zA-Z0-9_.-]+\.brick/1\b", txt):
            bad_hits.append(f"{p.relative_to(ROOT)}:{m.group(0)}")
    assert not bad_hits, f"forbidden .brick/1 wire protocol found: {bad_hits}"

    # Verify wire protocols remain intact in backend
    api_txt = (ROOT / "src" / "back" / "api.at").read_text(encoding="utf-8")
    assert "/api/fp/" in api_txt, "backend /api/fp/ routes must stay preserved"
    db_txt = (ROOT / "src" / "back" / "db.at").read_text(encoding="utf-8")
    assert "notes.fpack/1" in db_txt or "notes.fpack/1" in api_txt, "notes.fpack/1 must stay preserved"
    print("PASS NB-01 manifests, thin wrapper, and wire protocol safety")


def check_nb02_host_parity() -> None:
    note_src = (COMPONENTS / "note_host.at").read_text(encoding="utf-8")
    fp_src = (COMPONENTS / "fp_host.at").read_text(encoding="utf-8")
    suffixes = [
        "state_next",
        "op_key",
        "draft_key",
        "open_source_payload",
        "capture_payload",
        "update_payload",
        "get_payload",
        "receipt_payload",
        "result_current",
        "preview_text",
        "preview_inline",
        "preview_unlink",
    ]
    for suf in suffixes:
        nb = strip_comments_and_ws(extract_fn_body(note_src, f"note_{suf}"))
        fb = strip_comments_and_ws(extract_fn_body(fp_src, f"fp_{suf}"))
        # Normalize internal helper calls (`note_preview_*` <-> `fp_preview_*`)
        nb_norm = nb.replace("note_preview_", "X_preview_")
        fb_norm = fb.replace("fp_preview_", "X_preview_")
        assert nb_norm == fb_norm, f"parity mismatch for {suf}:\nNOTE:\n{nb}\nFP:\n{fb}"

    assert '"fp:" + principal + ":" + operation_id' in note_src
    assert '"fpdraft|" + user + "|" + host + "|" + target + "|" + instance' in note_src
    print(f"PASS NB-02 host adapter 1:1 parity ({len(suffixes)}/{len(suffixes)} functions)")


def run_gen_vue(tool: Path, project_dir: Path) -> Path:
    proc = subprocess.run([str(tool), "gen-vue", str(project_dir)], capture_output=True, text=True, timeout=180)
    if proc.returncode != 0:
        raise AssertionError(f"gen-vue failed on {project_dir} (rc={proc.returncode}):\n{proc.stderr[-1200:]}")
    out_dir = project_dir / "gen" / "front" / "vue"
    assert (out_dir / "src" / "App.vue").is_file(), f"missing App.vue in {out_dir}"
    return out_dir


def run_ace_smoke_if_weston(tool: Path, app_dir: Path, label: str) -> None:
    if not shutil.which("weston"):
        print(f"INFO {label} headless Weston not installed; ACE smoke skipped")
        return
    evidence = app_dir / "ace_evidence.json"
    proc = subprocess.run(
        [
            "bash",
            "-lc",
            f'set -euo pipefail; '
            f'RD=$(mktemp -d); export XDG_RUNTIME_DIR="$RD"; '
            f'weston --backend=headless-backend.so --socket=wayland-nb --width=800 --height=600 >/dev/null 2>&1 & WPID=$!; '
            f'trap "kill $WPID 2>/dev/null || true; rm -rf \\"$RD\\"" EXIT; '
            f'for i in $(seq 1 40); do [ -S "$RD/wayland-nb" ] && break; sleep 0.1; done; '
            f'export WAYLAND_DISPLAY=wayland-nb AUTO_UI_ENGINE=ace '
            f'AUTO_UI_EVIDENCE_PATH="{evidence}" '
            f'AUTO_UI_MIN_FRAMES=3 AUTO_UI_TICK_INTERVAL_MS=20 AUTO_UI_HOLD_MS=300 AUTO_UI_INSTANCES=1; '
            f'cd "{app_dir}" && "{tool}" --internal-vm-exec-ace src/front/app.at',
        ],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert proc.returncode == 0, f"ACE headless boot failed for {label}: rc={proc.returncode} stderr={proc.stderr[-600:]}"
    assert evidence.is_file(), f"ACE evidence file missing for {label}"
    print(f"PASS {label} headless Weston ACE boot (evidence written)")


def check_nb03_self_build(tool: Path) -> None:
    out = run_gen_vue(tool, ROOT)
    app_vue = (out / "src" / "App.vue").read_text(encoding="utf-8")
    nw_vue = (out / "src" / "components" / "NotesWidget.vue").read_text(encoding="utf-8")
    ne_vue = (out / "src" / "components" / "NoteEditor.vue").read_text(encoding="utf-8")
    fp_vue = (out / "src" / "components" / "FpNoteEditor.vue").read_text(encoding="utf-8")
    store_ts = (out / "src" / "stores" / "useNotesStore.ts").read_text(encoding="utf-8")

    assert "import NoteEditor from '@/components/NoteEditor.vue'" in app_vue
    assert "<NoteEditor " in app_vue
    assert "import NoteEditor from '@/components/NoteEditor.vue'" in nw_vue
    assert "<NoteEditor " in nw_vue
    assert "import NoteEditor from '@/components/NoteEditor.vue'" in fp_vue
    assert "@DraftEdit=\"DraftEdit\"" in fp_vue and "@SubmitText=\"SubmitText\"" in fp_vue and "@Rebase=\"Rebase\"" in fp_vue
    assert "function note_preview_text(" in ne_vue
    assert "function note_state_next(" in store_ts
    assert "function note_draft_key(" in store_ts
    assert "function note_open_source_payload(" in store_ts
    assert "'fpdraft|'" in store_ts or '"fpdraft|"' in store_ts
    print("PASS NB-03 auto-notes self gen-vue (NoteEditor + FpNoteEditor wrapper + useNotesStore)")


def check_nb04_and_nb05_cross_repo_consumers(tool: Path) -> None:
    # NB-04: canonical consumer (`dep notes-brick`)
    with tempfile.TemporaryDirectory(prefix="notes-brick-new-") as td:
        app = Path(td) / "host-new"
        (app / "src" / "front").mkdir(parents=True)
        (app / "pac.at").write_text(
            f'name: "host-new"\nversion: "0.1.0"\nscene: "ui"\nrender: "vue"\n'
            f'dep notes-brick {{\n    path: "{COMPONENTS}"\n}}\n',
            encoding="utf-8",
        )
        (app / "src" / "front" / "app.at").write_text(
            'use notes-brick.note_editor: NoteEditor\n'
            'use notes-brick.note_host: note_state_next, note_draft_key\n'
            'widget App {\n'
            '    model {\n'
            '        var draft str = "hello"\n'
            '        var state str = "idle"\n'
            '        var key str = ""\n'
            '    }\n'
            '    msg { OnEdit(str), OnSub(str), OnReb }\n'
            '    view {\n'
            '        col {\n'
            '            text .key {}\n'
            '            NoteEditor (mode: "edit", note_label: "Book 1", draft_text: .draft, save_state: .state, conflict_revision: 0, server_body: "", on_draft_edit: .OnEdit, on_submit_text: .OnSub, on_rebase: .OnReb) {}\n'
            '        }\n'
            '    }\n'
            '    on {\n'
            '        .OnEdit(v) -> {\n'
            '            .draft = v\n'
            '            .state = note_state_next(.state, "type")\n'
            '            .key = note_draft_key("local", "reader", "book:1", "edit")\n'
            '        }\n'
            '        .OnSub(t) -> {\n'
            '            .state = note_state_next(.state, "submit")\n'
            '        }\n'
            '        .OnReb -> {\n'
            '            .state = note_state_next(.state, "rebase")\n'
            '        }\n'
            '    }\n'
            '}\n',
            encoding="utf-8",
        )
        out = run_gen_vue(tool, app)
        av = (out / "src" / "App.vue").read_text(encoding="utf-8")
        nv = (out / "src" / "components" / "NoteEditor.vue").read_text(encoding="utf-8")
        assert "import NoteEditor from '@/components/NoteEditor.vue'" in av
        assert "function note_state_next(" in av and "function note_draft_key(" in av
        assert "function note_preview_text(" in nv
        print("PASS NB-04 canonical cross-repo consumer (`dep notes-brick` + `NoteEditor` + `note_host`)")

        # ACE widget-only smoke (native ACE resolves cross-dep widgets)
        ace_app = Path(td) / "ace-new"
        (ace_app / "src" / "front").mkdir(parents=True)
        (ace_app / "pac.at").write_text(
            f'name: "ace-new"\nversion: "0.1.0"\nscene: "ui"\nrender: "vue"\n'
            f'dep notes-brick {{\n    path: "{COMPONENTS}"\n}}\n',
            encoding="utf-8",
        )
        (ace_app / "src" / "front" / "app.at").write_text(
            'use notes-brick.note_editor: NoteEditor\n'
            'widget App {\n'
            '    model {\n'
            '        var draft str = "hello"\n'
            '    }\n'
            '    msg { OnEdit(str), OnSub(str), OnReb }\n'
            '    view {\n'
            '        col {\n'
            '            NoteEditor (mode: "edit", note_label: "Book 1", draft_text: .draft, save_state: "idle", conflict_revision: 0, server_body: "", on_draft_edit: .OnEdit, on_submit_text: .OnSub, on_rebase: .OnReb) {}\n'
            '        }\n'
            '    }\n'
            '    on {\n'
            '        .OnEdit(v) -> {\n'
            '            .draft = v\n'
            '        }\n'
            '        .OnSub(t) -> {\n'
            '            .draft = t\n'
            '        }\n'
            '        .OnReb -> {\n'
            '            .draft = "rebased"\n'
            '        }\n'
            '    }\n'
            '}\n',
            encoding="utf-8",
        )
        run_ace_smoke_if_weston(tool, ace_app, "NB-04")

    # NB-05: legacy consumer (`dep notesfp` + `FpNoteEditor` + `fp_host`)
    with tempfile.TemporaryDirectory(prefix="notes-brick-legacy-") as td:
        app = Path(td) / "host-legacy"
        (app / "src" / "front").mkdir(parents=True)
        (app / "pac.at").write_text(
            f'name: "host-legacy"\nversion: "0.1.0"\nscene: "ui"\nrender: "vue"\n'
            f'dep notesfp {{\n    path: "{COMPONENTS}"\n}}\n',
            encoding="utf-8",
        )
        (app / "src" / "front" / "app.at").write_text(
            'use notesfp.fp_editor: FpNoteEditor\n'
            'use notesfp.fp_host: fp_state_next, fp_draft_key\n'
            'widget App {\n'
            '    model {\n'
            '        var draft str = "legacy"\n'
            '        var state str = "idle"\n'
            '        var key str = ""\n'
            '    }\n'
            '    msg { OnEdit(str), OnSub(str), OnReb }\n'
            '    view {\n'
            '        col {\n'
            '            text .key {}\n'
            '            FpNoteEditor (mode: "edit", note_label: "Legacy Book", draft_text: .draft, save_state: .state, conflict_revision: 0, server_body: "", on_draft_edit: .OnEdit, on_submit_text: .OnSub, on_rebase: .OnReb) {}\n'
            '        }\n'
            '    }\n'
            '    on {\n'
            '        .OnEdit(v) -> {\n'
            '            .draft = v\n'
            '            .state = fp_state_next(.state, "type")\n'
            '            .key = fp_draft_key("local", "reader", "book:1", "edit")\n'
            '        }\n'
            '        .OnSub(t) -> {\n'
            '            .state = fp_state_next(.state, "submit")\n'
            '        }\n'
            '        .OnReb -> {\n'
            '            .state = fp_state_next(.state, "rebase")\n'
            '        }\n'
            '    }\n'
            '}\n',
            encoding="utf-8",
        )
        out = run_gen_vue(tool, app)
        av = (out / "src" / "App.vue").read_text(encoding="utf-8")
        fv = (out / "src" / "components" / "FpNoteEditor.vue").read_text(encoding="utf-8")
        nv = (out / "src" / "components" / "NoteEditor.vue").read_text(encoding="utf-8")
        assert "import FpNoteEditor from '@/components/FpNoteEditor.vue'" in av
        assert "function fp_state_next(" in av and "function fp_draft_key(" in av
        assert "note_state_next" not in av and "note_draft_key" not in av, "legacy App.vue must have zero unresolved note_* calls"
        assert "import NoteEditor from '@/components/NoteEditor.vue'" in fv
        assert "@DraftEdit=\"DraftEdit\"" in fv and "@SubmitText=\"SubmitText\"" in fv and "@Rebase=\"Rebase\"" in fv
        assert "function note_preview_text(" in nv
        print("PASS NB-05 legacy zero-breakage consumer (`dep notesfp` + `FpNoteEditor` + `fp_host`)")

        ace_app = Path(td) / "ace-legacy"
        (ace_app / "src" / "front").mkdir(parents=True)
        (ace_app / "pac.at").write_text(
            f'name: "ace-legacy"\nversion: "0.1.0"\nscene: "ui"\nrender: "vue"\n'
            f'dep notesfp {{\n    path: "{COMPONENTS}"\n}}\n',
            encoding="utf-8",
        )
        (ace_app / "src" / "front" / "app.at").write_text(
            'use notesfp.fp_editor: FpNoteEditor\n'
            'widget App {\n'
            '    model {\n'
            '        var draft str = "legacy"\n'
            '    }\n'
            '    msg { OnEdit(str), OnSub(str), OnReb }\n'
            '    view {\n'
            '        col {\n'
            '            FpNoteEditor (mode: "edit", note_label: "Legacy Book", draft_text: .draft, save_state: "idle", conflict_revision: 0, server_body: "", on_draft_edit: .OnEdit, on_submit_text: .OnSub, on_rebase: .OnReb) {}\n'
            '        }\n'
            '    }\n'
            '    on {\n'
            '        .OnEdit(v) -> {\n'
            '            .draft = v\n'
            '        }\n'
            '        .OnSub(t) -> {\n'
            '            .draft = t\n'
            '        }\n'
            '        .OnReb -> {\n'
            '            .draft = "rebased"\n'
            '        }\n'
            '    }\n'
            '}\n',
            encoding="utf-8",
        )
        run_ace_smoke_if_weston(tool, ace_app, "NB-05")


def main() -> int:
    tool = find_auto_ui_tool()
    check_nb01_manifests_and_wire_safety()
    check_nb02_host_parity()
    check_nb03_self_build(tool)
    check_nb04_and_nb05_cross_repo_consumers(tool)
    print("ALL PASS: verify_notes_brick_migration (NB-01..NB-05)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
