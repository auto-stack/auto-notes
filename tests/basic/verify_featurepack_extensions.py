#!/usr/bin/env python3
"""verify_featurepack_extensions.py — NOTES-008 服务面永久验证入口（X-01～X-16 + 复审修复 X-17～X-24）。

用法（auto-notes 仓根）：
    python tests/basic/verify_featurepack_extensions.py [--service-exe <notes-back.exe>] [--keep]

约定（NOTES-008 §6）：隔离数据目录/端口、只回收自有 PID；断言失败非零返回；
检索 oracle = 直读同一隔离 SQLite（不经被测接口）。每用例 ≤10 秒（启动/准备单列）。
被测二进制绑定（NOTES-008 复审 F-09）：默认解析**本检出自己**的后端 debug exe
（`rust-workspace/auto-notes-*-back` 成员 → `.cargo/config.toml` 的 target-dir →
`debug/<成员>.exe`），并核对其生成 Rust 含本树 `src/back/*.at` 的全部函数名、exe 不早于
生成件；解析/绑定失败给具名准备失败（exit 3，`PREP_FAILED:`），不按 mtime 另选别处的
exe，也不在测试内触发构建。可用 `--service-exe` / `NOTES_SERVICE_EXE` 显式指定。
工件目录：`NOTES008_ARTIFACTS`，缺省系统临时目录下的 `notes008-ext/`（不写任何仓库、
不依赖 plan-artifacts）。
"""
import argparse
import json
import os
import secrets
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import re
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.resolve().parents[1]
ARTIFACTS = Path(os.environ.get("NOTES008_ARTIFACTS") or (Path(tempfile.gettempdir()) / "notes008-ext"))
IF_V1 = "notes.fpack/1"
PASS, FAIL = [], []
PORT = 17893
BASE = "http://127.0.0.1:%d" % PORT


def check(cond, name, detail=""):
    if cond:
        PASS.append(name)
        print("PASS", name, flush=True)
    else:
        FAIL.append(name)
        print("FAIL", name, "::", str(detail)[:300], flush=True)
    return cond


def http(method, path, body=None, timeout=30):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode()
    except urllib.error.HTTPError as e:
        return {"__http": e.code, "__body": e.read().decode()[:200]}
    except Exception as e:
        return {"__status": 0, "__err": str(e)[:120]}
    out = json.loads(raw)
    for _ in range(2):
        if isinstance(out, str):
            try:
                out = json.loads(out)
            except Exception:
                break
    return out


def wait_ready(timeout=120):
    t0 = time.time()
    while time.time() - t0 < timeout:
        h = http("GET", "/api/health")
        if isinstance(h, dict) and h.get("status") == "ok":
            return True
        time.sleep(0.5)
    return False


AUTO_ROOT_NAMES = ("AUTO_LANG_ROOT", "AUTO_MAN_ROOT", "AUTO_DOWN_ROOT", "AUTO_UI_ROOT", "AUTO_WEB_ROOT")
AUTO_SIBLINGS = ("auto-lang", "auto-man", "auto-down", "auto-ui", "auto-web")


class PrepFailed(Exception):
    """具名准备失败（test-discipline：缺/陈旧前置回构建阶段，测试不自行构建）。"""


def resolve_service_exe(explicit):
    """被测 exe = 本检出自己生成的 debug 后端，且与当前源码绑定（F-09）。"""
    if explicit:
        exe = Path(explicit)
        if not exe.is_file():
            raise PrepFailed("PREP_MISSING: --service-exe not found: %s" % exe)
        return exe
    ws = ROOT / "rust-workspace"
    members = sorted(p for p in ws.glob("auto-notes-*-back") if (p / "Cargo.toml").is_file())
    if len(members) != 1:
        raise PrepFailed("PREP_MISSING: expected one generated member under %s (found %d); run "
                         "`cd rust-workspace && cargo build -p <member>`" % (ws, len(members)))
    member = members[0]
    cfg = ws / ".cargo" / "config.toml"
    target = None
    if cfg.is_file():
        m = re.search(r'^\s*target-dir\s*=\s*"([^"]+)"', cfg.read_text(encoding="utf-8"), re.M)
        if m:
            # cargo 以调用目录（工作区根，`.cargo/` 的上一级）解析相对路径。
            target = (ws / m.group(1)).resolve()
    if target is None:
        raise PrepFailed("PREP_MISSING: cannot resolve target-dir from %s" % cfg)
    exe = target / "debug" / (member.name + ".exe")
    if not exe.is_file():
        raise PrepFailed("PREP_MISSING: %s not built; run `cd rust-workspace && cargo build -p %s`"
                         % (exe, member.name))
    gen_files = sorted((member / "src").glob("*.rs"))
    if not gen_files:
        raise PrepFailed("PREP_STALE: no generated Rust under %s" % (member / "src"))
    gen = "".join(f.read_text(encoding="utf-8", errors="replace") for f in gen_files)
    names = []
    for at in sorted((ROOT / "src" / "back").glob("*.at")):
        names += re.findall(r"^\s*(?:pub\s+)?fn\s+(\w+)\s*\(", at.read_text(encoding="utf-8"), re.M)
    missing = [n for n in names if ("fn %s(" % n) not in gen]
    if missing:
        raise PrepFailed("PREP_STALE: generated Rust lacks %d function(s) of this tree's src/back "
                         "(e.g. %s); regenerate + rebuild" % (len(missing), ",".join(missing[:4])))
    newest_gen = max(f.stat().st_mtime for f in gen_files)
    if exe.stat().st_mtime < newest_gen:
        raise PrepFailed("PREP_STALE: %s is older than the generated Rust; rebuild" % exe)
    return exe


def auto_roots():
    """`auto` 工具的各仓根：先取环境，再按主检出的同级目录布局推导；缺则具名失败。"""
    out = {}
    for env_name, sib in zip(AUTO_ROOT_NAMES, AUTO_SIBLINGS):
        v = os.environ.get(env_name)
        if not v:
            cp = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--path-format=absolute",
                                 "--git-common-dir"], capture_output=True, text=True)
            common = Path(cp.stdout.strip()) if cp.returncode == 0 and cp.stdout.strip() else None
            base = common.parent.parent if common else None
            cand = (base / sib) if base else None
            if not cand or not cand.is_dir():
                raise PrepFailed("PREP_MISSING: %s unresolved (env %s or sibling %s of the main checkout)"
                                 % (sib, env_name, cand))
            v = str(cand)
        out[env_name] = v
    return out


def spawn(service_exe, data_dir, policy, log_path):
    env = dict(os.environ)
    env["NOTES_DATA_DIR"] = str(data_dir)
    env["NOTES_TEST_MODE"] = "1"
    env["AUTO_ALLOW_PARTIAL_DB"] = "1"
    env["NOTES_FP_POLICY"] = str(policy)
    env["AUTO_HTTP_PORT"] = str(PORT)
    log_f = open(log_path, "w", encoding="utf-8")
    proc = subprocess.Popen([str(service_exe)], cwd=str(ROOT), env=env, stdout=log_f,
                            stderr=subprocess.STDOUT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return proc, log_f


def kill_tree(proc):
    if proc and proc.poll() is None:
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
        time.sleep(1)


def src_snapshot(cred_book, quote, salt=None):
    return json.dumps({
        "book_id": cred_book,
        "source_hash": (salt or secrets.token_hex(32)),
        "title": "书-" + cred_book.split(":")[-1],
        "author": "作者",
        "quote": quote,
        "locator": {"kind": "reader_para", "value": json.dumps({"chapter_number": 1, "para_index": 3})},
        "chapter": 1,
    }, ensure_ascii=False)


def capture(cred, book, quote, text, op):
    return http("POST", "/api/fp/v1/capture", {
        "cred": cred, "interface_version": IF_V1, "attempt_id": "att-" + op, "operation_id": op,
        "source_json": src_snapshot(book, quote), "text": text})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--service-exe", default=os.environ.get("NOTES_SERVICE_EXE", ""))
    ap.add_argument("--keep", action="store_true")
    args = ap.parse_args()

    run_dir = ARTIFACTS / ("ext-run-" + time.strftime("%Y%m%d-%H%M%S"))
    if run_dir.exists():
        shutil.rmtree(run_dir, ignore_errors=True)
    run_dir.mkdir(parents=True)
    data_dir = run_dir / "data"
    data_dir.mkdir()

    cred_full = secrets.token_hex(32)
    cred_old = secrets.token_hex(32)
    cred_scope1 = secrets.token_hex(32)
    ops_full = ["capture", "read", "list_by_book", "update", "receipt", "tags", "search", "import", "delete", "restore"]
    policy = {"entries": [
        {"cred": cred_full, "principal": "fp-ext-full", "operations": ops_full, "book_scopes": ["book:ext1", "book:ext2"]},
        {"cred": cred_old, "principal": "fp-ext-old", "operations": ["capture", "read", "list_by_book", "update", "receipt"],
         "book_scopes": ["book:ext1", "book:ext2"]},
        {"cred": cred_scope1, "principal": "fp-ext-s1", "operations": ops_full, "book_scopes": ["book:ext1"]},
    ]}
    policy_path = run_dir / "fp-policy.json"
    policy_path.write_text(json.dumps(policy, ensure_ascii=False, indent=1), encoding="utf-8")

    try:
        svc = resolve_service_exe(args.service_exe)
        roots = auto_roots()
    except PrepFailed as e:
        print("PREP_FAILED:", e, flush=True)
        return 3
    print("service-exe:", svc, flush=True)
    proc, log_f = spawn(svc, data_dir, policy_path, run_dir / "service.log")
    ok = wait_ready()
    if not ok:
        print("FATAL: service not ready", flush=True)
        kill_tree(proc)
        return 2
    try:
        env = lambda c: {"cred": c, "interface_version": IF_V1}
        db_file = data_dir / "inbox.db"

        def sql_rows(sql, params=()):
            con = sqlite3.connect(str(db_file))
            try:
                return con.execute(sql, params).fetchall()
            finally:
                con.close()

        def note_state(nid):
            rows = sql_rows("SELECT state, revision, body, tags_json, title FROM notes WHERE note_id=?", (nid,))
            return rows[0] if rows else None

        # ── X-01 采集两本书（旧端点零改动） ──
        t0 = time.time()
        c1 = capture(cred_full, "book:ext1", "琥珀狐狸", "跨书检索样本 琥珀 一", "x01-cap1")
        c2 = capture(cred_full, "book:ext2", "山月照人", "另一本书里的 琥珀 样本", "x01-cap2")
        n1 = c1.get("note", {}).get("note_id", "")
        n2 = c2.get("note", {}).get("note_id", "")
        check(c1.get("ok") and c2.get("ok") and c1["note"]["revision"] == 1 and c2["note"]["revision"] == 1,
              "X-01 capture two books", (c1, c2))
        print("  X-01 %.2fs" % (time.time() - t0))

        # ── X-02 跨书检索 vs SQLite oracle ──
        t0 = time.time()
        s = http("POST", "/api/fp/v1/search", {**env(cred_full), "query": "琥珀", "book_ids_json": "", "cursor": 0, "limit": 100})
        pat = "%琥珀%"
        oracle = sql_rows("SELECT note_id FROM notes WHERE state='active' AND book_id IN ('book:ext1','book:ext2') AND "
                          "(lower(title) LIKE lower(?) OR lower(body) LIKE lower(?) OR lower(tags_json) LIKE lower(?)) "
                          "ORDER BY seq DESC", (pat, pat, pat))
        got = [it["note_id"] for it in s.get("items", [])]
        check(s.get("ok") and got == [r[0] for r in oracle] and s.get("total") == len(oracle),
              "X-02 search cross-book = sqlite oracle", (s.get("total"), got, [r[0] for r in oracle]))
        print("  X-02 %.2fs" % (time.time() - t0))

        # ── X-03 大小写折叠 ──
        t0 = time.time()
        ca = capture(cred_full, "book:ext1", "CaseProbe", "Mixed Case Token ABCdef", "x03-cap")
        na = ca.get("note", {}).get("note_id", "")
        lo = http("POST", "/api/fp/v1/search", {**env(cred_full), "query": "abcdef", "book_ids_json": "", "cursor": 0, "limit": 50})
        up = http("POST", "/api/fp/v1/search", {**env(cred_full), "query": "ABCDEF", "book_ids_json": "", "cursor": 0, "limit": 50})
        cjk = http("POST", "/api/fp/v1/search", {**env(cred_full), "query": "琥珀", "book_ids_json": "", "cursor": 0, "limit": 50})
        check(na and [i["note_id"] for i in lo.get("items", [])] == [i["note_id"] for i in up.get("items", [])]
              and na in [i["note_id"] for i in lo.get("items", [])] and cjk.get("total", 0) >= 2,
              "X-03 case folding (ascii; cjk unaffected)", (lo.get("total"), up.get("total"), cjk.get("total")))
        print("  X-03 %.2fs" % (time.time() - t0))

        # ── X-04 分页：total 一致、无重无漏、末页无游标 ──
        t0 = time.time()
        page1 = http("POST", "/api/fp/v1/search", {**env(cred_full), "query": "琥珀", "book_ids_json": "", "cursor": 0, "limit": 1})
        ids = [i["note_id"] for i in page1.get("items", [])]
        guard = 0
        cur = page1.get("next_cursor")
        while cur and guard < 20:
            guard += 1
            p = http("POST", "/api/fp/v1/search", {**env(cred_full), "query": "琥珀", "book_ids_json": "", "cursor": cur, "limit": 1})
            ids += [i["note_id"] for i in p.get("items", [])]
            cur = p.get("next_cursor")
        allrows = [r[0] for r in sql_rows("SELECT note_id FROM notes WHERE state='active' AND lower(body) LIKE '%琥珀%' ORDER BY seq DESC")]
        check(page1.get("total") == len(allrows) == len(ids) and ids == allrows and cur is None,
              "X-04 paging consistent (total/no dup/no miss)", (page1.get("total"), len(ids), len(allrows)))
        print("  X-04 %.2fs" % (time.time() - t0))

        # ── X-05 越界范围 ──
        t0 = time.time()
        out = http("POST", "/api/fp/v1/search", {**env(cred_full), "query": "琥珀", "book_ids_json": "[\"book:other\"]", "cursor": 0, "limit": 10})
        mixed = http("POST", "/api/fp/v1/search", {**env(cred_full), "query": "琥珀", "book_ids_json": "[\"book:other\",\"book:ext2\"]", "cursor": 0, "limit": 10})
        check(out.get("ok") and out.get("total") == 0 and all(i["book_id"] == "book:ext2" for i in mixed.get("items", [])),
              "X-05 out-of-scope trimmed", (out.get("total"), [i["book_id"] for i in mixed.get("items", [])]))
        print("  X-05 %.2fs" % (time.time() - t0))

        # ── X-06 标签读写与上限 ──
        t0 = time.time()
        tg = http("POST", "/api/fp/v1/tags", {**env(cred_full), "attempt_id": "a-x06", "note_id": n1,
                                                "expected_revision": 1, "tags_json": "[\"重点\",\"待查\",\"甲\"]", "operation_id": "x06-tags"})
        g = http("POST", "/api/fp/v1/get", {**env(cred_full), "note_id": n1})
        bad = http("POST", "/api/fp/v1/tags", {**env(cred_full), "attempt_id": "a-x06b", "note_id": n1, "expected_revision": 2,
                                                "tags_json": json.dumps(["t%d" % i for i in range(11)]), "operation_id": "x06-bad"})
        long1 = http("POST", "/api/fp/v1/tags", {**env(cred_full), "attempt_id": "a-x06c", "note_id": n1, "expected_revision": 2,
                                                "tags_json": json.dumps(["长" * 33], ensure_ascii=False), "operation_id": "x06-long"})
        nonarr = http("POST", "/api/fp/v1/tags", {**env(cred_full), "attempt_id": "a-x06d", "note_id": n1, "expected_revision": 2,
                                                 "tags_json": "not json", "operation_id": "x06-nonarr"})
        st = note_state(n1)
        check(tg.get("ok") and tg["note"]["tags"] == ["重点", "待查", "甲"] and g["note"]["tags"] == ["重点", "待查", "甲"]
              and bad.get("err_code") == "invalid_request" and st[1] == 2 and json.loads(st[3]) == ["重点", "待查", "甲"]
              and long1.get("err_code") == "invalid_request" and nonarr.get("err_code") == "invalid_request"
              and note_state(n1) == st,
              "X-06 tags write/read/limit(+zero write)", (tg.get("note", {}).get("tags"), bad.get("err_code"),
                                                        long1.get("err_code"), nonarr.get("err_code"), st))
        print("  X-06 %.2fs" % (time.time() - t0))

        # ── X-07 导入保留 note_id 且推进计数器 ──
        t0 = time.time()
        entries = [
            {"note_id": "n-999999", "source_json": src_snapshot("book:ext1", "导入甲"), "text": "导入正文 甲", "tags_json": "[\"导入\"]"},
            {"note_id": "custom-1", "source_json": src_snapshot("book:ext1", "导入乙"), "text": "导入正文 乙", "tags_json": "[]"},
        ]
        imp = http("POST", "/api/fp/v1/import", {**env(cred_full), "attempt_id": "a-x07", "operation_id": "x07-imp",
                                                 "on_conflict": "skip", "entries_json": json.dumps(entries, ensure_ascii=False)})
        g1 = http("POST", "/api/fp/v1/get", {**env(cred_full), "note_id": "n-999999"})
        g2 = http("POST", "/api/fp/v1/get", {**env(cred_full), "note_id": "custom-1"})
        cnew = capture(cred_full, "book:ext1", "计数器探针", "计数器推进后新建", "x07-cap")
        check(imp.get("ok") and g1.get("ok") and g2.get("ok") and g1["note"]["body"] == "导入正文 甲"
              and g1["note"]["tags"] == ["导入"] and g2.get("ok")
              and int(cnew.get("note", {}).get("note_id", "n-0").split("-")[1]) > 999999,
              "X-07 import preserves note_id + counter advanced", (imp.get("receipts"), cnew.get("note", {}).get("note_id")))
        print("  X-07 %.2fs" % (time.time() - t0))

        # ── X-08 重复：同 op 重放 / 异 op 同内容 duplicate ──
        t0 = time.time()
        one = json.dumps([{"note_id": "n-777001", "source_json": src_snapshot("book:ext1", "重放甲"), "text": "重放正文", "tags_json": "[]"}], ensure_ascii=False)
        a = http("POST", "/api/fp/v1/import", {**env(cred_full), "attempt_id": "a-x08a", "operation_id": "x08-imp", "on_conflict": "skip", "entries_json": one})
        b = http("POST", "/api/fp/v1/import", {**env(cred_full), "attempt_id": "a-x08b", "operation_id": "x08-imp", "on_conflict": "skip", "entries_json": one})
        c = http("POST", "/api/fp/v1/import", {**env(cred_full), "attempt_id": "a-x08c", "operation_id": "x08-imp-2", "on_conflict": "skip", "entries_json": one})
        check(b.get("replayed") is True and a.get("receipt", {}).get("request_id") == b.get("receipt", {}).get("request_id")
              and c.get("receipts", [{}])[0].get("status") == "duplicate", "X-08 replay + duplicate", (b.get("replayed"), c.get("receipts")))
        print("  X-08 %.2fs" % (time.time() - t0))

        # ── X-09 冲突：跳过不变 / 覆盖推进 revision ──
        t0 = time.time()
        diff = json.dumps([{"note_id": "n-777001", "source_json": src_snapshot("book:ext1", "重放甲"), "text": "冲突正文", "tags_json": "[]"}], ensure_ascii=False)
        sk = http("POST", "/api/fp/v1/import", {**env(cred_full), "attempt_id": "a-x09a", "operation_id": "x09-skip", "on_conflict": "skip", "entries_json": diff})
        before = note_state("n-777001")
        rp = http("POST", "/api/fp/v1/import", {**env(cred_full), "attempt_id": "a-x09b", "operation_id": "x09-rep", "on_conflict": "replace", "entries_json": diff})
        after = note_state("n-777001")
        check(sk.get("receipts", [{}])[0].get("status") == "conflict" and before[2] == "重放正文"
              and rp.get("receipts", [{}])[0].get("status") == "committed" and after[2] == "冲突正文" and after[1] == before[1] + 1,
              "X-09 conflict skip/replace", (sk.get("receipts"), before, after))
        print("  X-09 %.2fs" % (time.time() - t0))

        # ── X-10 伪造来源：逐条 invalid 零写 ──
        t0 = time.time()
        forged = [
            {"note_id": "n-777002", "source_json": json.dumps({"book_id": "book:ext1", "source_hash": "v1", "title": "t", "author": "a",
                                                               "quote": "q", "locator": {"kind": "k", "value": "v"}}), "text": "x", "tags_json": "[]"},
            {"note_id": "n-777003", "source_json": json.dumps({"book_id": "book:ext1"}, ensure_ascii=False), "text": "x", "tags_json": "[]"},
            {"note_id": "n-777004", "source_json": src_snapshot("book:other", "越界"), "text": "x", "tags_json": "[]"},
            {"note_id": "n-777005", "source_json": src_snapshot("book:ext1", "超长" + "长" * 300), "text": "x", "tags_json": "[]"},
        ]
        imp = http("POST", "/api/fp/v1/import", {**env(cred_full), "attempt_id": "a-x10", "operation_id": "x10-imp",
                                                 "on_conflict": "skip", "entries_json": json.dumps(forged, ensure_ascii=False)})
        sts = [r.get("status") for r in imp.get("receipts", [])]
        written = [r for r in ("n-777002", "n-777003", "n-777004", "n-777005") if note_state(r)]
        check(sts == ["invalid", "invalid", "permission_denied", "invalid"] and not written,
              "X-10 forged sources rejected (zero write)", (imp.get("receipts"), written))
        print("  X-10 %.2fs" % (time.time() - t0))

        # ── X-11 非法 note_id ──
        t0 = time.time()
        bad_ids = ["../evil", "", "x" * 65, "n-", "n-abc"]
        rr = []
        for i, bid_ in enumerate(bad_ids):
            e = [{"note_id": bid_, "source_json": src_snapshot("book:ext1", "坏ID%d" % i), "text": "正文%d" % i, "tags_json": "[]"}]
            r = http("POST", "/api/fp/v1/import", {**env(cred_full), "attempt_id": "a-x11-%d" % i, "operation_id": "x11-%d" % i,
                                                   "on_conflict": "skip", "entries_json": json.dumps(e, ensure_ascii=False)})
            rr.append(r.get("receipts", [{}])[0].get("status"))
        check(rr == ["invalid"] * len(bad_ids), "X-11 invalid note_id rejected", rr)
        print("  X-11 %.2fs" % (time.time() - t0))

        # ── X-12 delete/restore 语义 ──
        t0 = time.time()
        g = http("POST", "/api/fp/v1/get", {**env(cred_full), "note_id": n2})
        rev = g["note"]["revision"]
        d1 = http("POST", "/api/fp/v1/delete", {**env(cred_full), "attempt_id": "a-x12a", "note_id": n2, "expected_revision": rev, "operation_id": "x12-del"})
        lst = http("POST", "/api/fp/v1/list", {**env(cred_full), "book_id": "book:ext2", "cursor": 0, "limit": 50})
        g_trash = http("POST", "/api/fp/v1/get", {**env(cred_full), "note_id": n2})
        d2 = http("POST", "/api/fp/v1/delete", {**env(cred_full), "attempt_id": "a-x12b", "note_id": n2, "expected_revision": d1["receipt"]["revision"], "operation_id": "x12-del2"})
        stale = http("POST", "/api/fp/v1/restore", {**env(cred_full), "attempt_id": "a-x12c", "note_id": n2, "expected_revision": 1, "operation_id": "x12-res-stale"})
        rs = http("POST", "/api/fp/v1/restore", {**env(cred_full), "attempt_id": "a-x12d", "note_id": n2, "expected_revision": d1["receipt"]["revision"], "operation_id": "x12-res"})
        check(d1.get("ok") and d1["note"]["state"] == "trashed" and all(i["note_id"] != n2 for i in lst.get("items", []))
              and d2.get("receipt", {}).get("status") == "duplicate" and stale.get("err_code") == "revision_conflict"
              and rs.get("ok") and rs["note"]["state"] == "active"
              and g_trash.get("ok") and g_trash["note"]["state"] == "trashed"
              and g_trash["note"]["revision"] == d1["receipt"]["revision"],
              "X-12 delete/restore (+get trashed, duplicate, stale rev)", (d1.get("receipt"), d2.get("receipt"), stale.get("err_code"),
                                                                     (g_trash.get("note") or {}).get("state"), rs.get("note", {}).get("state")))
        print("  X-12 %.2fs" % (time.time() - t0))

        # ── X-13 越权删除（scope1 凭据删 ext2 的笔记） ──
        t0 = time.time()
        dz = http("POST", "/api/fp/v1/delete", {**env(cred_scope1), "attempt_id": "a-x13", "note_id": n2,
                                                "expected_revision": rs["receipt"]["revision"], "operation_id": "x13-del"})
        st = note_state(n2)
        check(dz.get("err_code") == "permission_denied" and st[0] == "active", "X-13 delete out-of-scope denied", (dz, st))
        print("  X-13 %.2fs" % (time.time() - t0))

        # ── X-14 政策缺新操作 → 拒绝；补上后通过 ──
        t0 = time.time()
        d_old = http("POST", "/api/fp/v1/search", {**env(cred_old), "query": "琥珀", "book_ids_json": "", "cursor": 0, "limit": 5})
        pol = json.loads(policy_path.read_text(encoding="utf-8"))
        for e in pol["entries"]:
            if e["cred"] == cred_old:
                e["operations"].append("search")
        policy_path.write_text(json.dumps(pol, ensure_ascii=False, indent=1), encoding="utf-8")
        d_new = http("POST", "/api/fp/v1/search", {**env(cred_old), "query": "琥珀", "book_ids_json": "", "cursor": 0, "limit": 5})
        check(d_old.get("err_code") == "permission_denied" and d_new.get("ok") is True,
              "X-14 missing operation denied then granted", (d_old.get("err_code"), d_new.get("ok")))
        print("  X-14 %.2fs" % (time.time() - t0))

        # ── X-17 import 越权（复审 F-01）：既有行的书也必须过 scope 门 ──
        # 单书凭据（book:ext1）对 ext2 的笔记 n2：skip/replace 都逐条 permission_denied、
        # 零写、回执不带 revision / err_detail；同批合法条目照常提交（逐条隔离）。
        t0 = time.time()
        before17 = note_state(n2)
        e_bad = [{"note_id": n2, "source_json": src_snapshot("book:ext1", "越权改写"), "text": "越权改写", "tags_json": "[\"pwn\"]"}]
        e_ok = [{"note_id": "n-777101", "source_json": src_snapshot("book:ext1", "同批合法"), "text": "同批合法正文", "tags_json": "[]"}]
        sk17 = http("POST", "/api/fp/v1/import", {**env(cred_scope1), "attempt_id": "a-x17a", "operation_id": "x17-skip",
                                                 "on_conflict": "skip", "entries_json": json.dumps(e_bad + e_ok, ensure_ascii=False)})
        mid17 = note_state(n2)
        rp17 = http("POST", "/api/fp/v1/import", {**env(cred_scope1), "attempt_id": "a-x17b", "operation_id": "x17-rep",
                                                 "on_conflict": "replace", "entries_json": json.dumps(e_bad, ensure_ascii=False)})
        # 同批内合法条目 + 越权既有行：合法条目仍提交（逐条回执，不整笔失败）。
        e_ok2 = [{"note_id": "n-777102", "source_json": src_snapshot("book:ext1", "同批合法二"), "text": "同批合法正文二", "tags_json": "[]"}]
        mix17 = http("POST", "/api/fp/v1/import", {**env(cred_scope1), "attempt_id": "a-x17c", "operation_id": "x17-mix",
                                                  "on_conflict": "replace", "entries_json": json.dumps(e_ok2 + e_bad, ensure_ascii=False)})
        after17 = note_state(n2)
        r_sk = sk17.get("receipts", [{}, {}])
        r_rp = rp17.get("receipts", [{}])
        r_mix = mix17.get("receipts", [{}, {}])
        ok17 = (sk17.get("ok") is True and r_sk[0].get("status") == "permission_denied"
                and "revision" not in r_sk[0] and "err_detail" not in r_sk[0] and r_sk[0].get("note_id") == n2
                and r_sk[1].get("status") == "committed"
                and mid17 == before17
                and rp17.get("ok") is True and r_rp[0].get("status") == "permission_denied" and "revision" not in r_rp[0]
                and after17 == before17
                and r_mix[0].get("status") == "committed" and r_mix[1].get("status") == "permission_denied"
                and note_state("n-777101") is not None and note_state("n-777102") is not None
                and note_state("n-777101")[2] == "同批合法正文")
        check(ok17, "X-17 import existing-row out-of-scope denied (zero write, no revision leak)",
              (sk17.get("receipts"), rp17.get("receipts"), mix17.get("receipts"), before17, after17))
        print("  X-17 %.2fs" % (time.time() - t0))

        # ── X-18 坏输入零写（复审 F-02）：tags 根节点非数组 → invalid_request ──
        t0 = time.time()
        n18 = capture(cred_full, "book:ext1", "坏输入载体", "标签坏输入载体", "x18-cap").get("note", {}).get("note_id", "")
        before18 = note_state(n18)
        bad_roots = ['"abc"', "5", "{}", "not json", "null", "true"]
        codes = []
        for i, tj in enumerate(bad_roots):
            r = http("POST", "/api/fp/v1/tags", {**env(cred_full), "attempt_id": "a-x18-%d" % i, "note_id": n18,
                                                "expected_revision": 1, "tags_json": tj, "operation_id": "x18-%d" % i})
            codes.append(r.get("err_code"))
        imp18 = http("POST", "/api/fp/v1/import", {**env(cred_full), "attempt_id": "a-x18-imp", "operation_id": "x18-imp",
                                                  "on_conflict": "skip",
                                                  "entries_json": json.dumps([
                                                      {"note_id": "n-777103", "source_json": src_snapshot("book:ext1", "坏标签"), "text": "x", "tags_json": "not json"},
                                                      {"note_id": "n-777104", "source_json": src_snapshot("book:ext1", "坏标签"), "text": "x", "tags_json": "5"},
                                                      {"note_id": "n-777105", "source_json": src_snapshot("book:ext1", "坏标签"), "text": "x", "tags_json": "{}"},
                                                      {"note_id": "n-777106", "source_json": src_snapshot("book:ext1", "好标签"), "text": "x", "tags_json": "[\"好\"]"}], ensure_ascii=False)})
        nonarr_entries = http("POST", "/api/fp/v1/import", {**env(cred_full), "attempt_id": "a-x18-obj", "operation_id": "x18-obj",
                                                           "on_conflict": "skip", "entries_json": '{"note_id":"n-777107"}'})
        st18 = [note_state(x) for x in ("n-777103", "n-777104", "n-777105")]
        imp_codes = [r.get("status") for r in imp18.get("receipts", [])]
        check(codes == ["invalid_request"] * len(bad_roots) and note_state(n18) == before18
              and imp_codes == ["invalid", "invalid", "invalid", "committed"] and st18 == [None, None, None]
              and note_state("n-777106") is not None and nonarr_entries.get("err_code") == "invalid_request",
              "X-18 non-array tags rejected (zero write; import entry invalid)",
              (codes, note_state(n18), imp18.get("receipts"), nonarr_entries.get("err_code")))
        print("  X-18 %.2fs" % (time.time() - t0))

        # ── X-19 字节上限（复审 F-03）：按 UTF-8 字节，不按字符 ──
        t0 = time.time()
        n19 = capture(cred_full, "book:ext1", "字节上限", "字节上限载体", "x19-cap").get("note", {}).get("note_id", "")
        q = lambda **k: http("POST", "/api/fp/v1/search", {**env(cred_full), "query": "琥珀", "book_ids_json": "", "cursor": 0, "limit": 10, **k})

        def tag_call(rev, tags):
            return http("POST", "/api/fp/v1/tags", {**env(cred_full), "attempt_id": "a-x19-%d" % rev, "note_id": n19,
                                                    "expected_revision": rev, "tags_json": json.dumps(tags, ensure_ascii=False),
                                                    "operation_id": "x19-%d" % rev})
        r30 = tag_call(1, ["字" * 10])      # 30 字节 → 接受
        r33 = tag_call(2, ["字" * 11])      # 33 字节 → 拒
        r32e = tag_call(2, ["😀" * 8])      # 32 字节（4 字节/字符）→ 接受
        r36e = tag_call(3, ["😀" * 9])      # 36 字节 → 拒
        st19 = note_state(n19)
        q198 = q(query="字" * 66)           # 198 字节 → ok
        q201 = q(query="字" * 67)           # 201 字节 → invalid_request
        q200 = q(query="字" * 66 + "ab")    # 200 字节 → ok
        ids_ok = http("POST", "/api/fp/v1/import", {**env(cred_full), "attempt_id": "a-x19-id", "operation_id": "x19-id", "on_conflict": "skip",
                                                   "entries_json": json.dumps([
                                                       {"note_id": "x" * 64, "source_json": src_snapshot("book:ext1", "id64"), "text": "x", "tags_json": "[]"},
                                                       {"note_id": "x" * 65, "source_json": src_snapshot("book:ext1", "id65"), "text": "x", "tags_json": "[]"}])})
        id_codes = [r.get("status") for r in ids_ok.get("receipts", [])]
        check(r30.get("ok") is True and r33.get("err_code") == "invalid_request" and r32e.get("ok") is True
              and r36e.get("err_code") == "invalid_request" and st19[1] == 3
              and q198.get("ok") is True and q201.get("err_code") == "invalid_request" and q200.get("ok") is True
              and id_codes == ["committed", "invalid"],
              "X-19 byte limits are UTF-8 bytes (tags<=32, query<=200, note_id<=64)",
              (r30.get("ok"), r33.get("err_code"), r32e.get("ok"), r36e.get("err_code"), st19[1],
               q198.get("err_code"), q201.get("err_code"), q200.get("err_code"), id_codes))
        print("  X-19 %.2fs" % (time.time() - t0))

        # ── X-20 note_id 规范化（复审 F-04）：前导零 = 同一 ID，逐条回执不整笔失败 ──
        t0 = time.time()
        b20 = [
            {"note_id": "n-000777201", "source_json": src_snapshot("book:ext1", "规范甲"), "text": "规范正文", "tags_json": "[]"},
            {"note_id": "n-000777202", "source_json": src_snapshot("book:ext1", "规范乙"), "text": "规范乙", "tags_json": "[]"},
        ]
        first20 = http("POST", "/api/fp/v1/import", {**env(cred_full), "attempt_id": "a-x20a", "operation_id": "x20-a", "on_conflict": "skip",
                                                    "entries_json": json.dumps(b20, ensure_ascii=False)})
        # 同批：n-777201 已存在（规范形态落库）→ n-000777201 同内容 duplicate；不同内容 → conflict
        b20b = [
            {"note_id": "n-000777201", "source_json": b20[0]["source_json"], "text": "规范正文", "tags_json": "[]"},
            {"note_id": "n-0777202", "source_json": src_snapshot("book:ext1", "规范乙二"), "text": "规范乙改", "tags_json": "[]"},
            {"note_id": "n-000777203", "source_json": src_snapshot("book:ext1", "规范丙"), "text": "规范丙", "tags_json": "[]"},
        ]
        second20 = http("POST", "/api/fp/v1/import", {**env(cred_full), "attempt_id": "a-x20b", "operation_id": "x20-b", "on_conflict": "skip",
                                                     "entries_json": json.dumps(b20b, ensure_ascii=False)})
        st20a = note_state("n-777201")
        st20b = note_state("n-777203")
        rs20 = second20.get("receipts", [])
        ids20 = [r.get("note_id") for r in first20.get("receipts", [])] + [r.get("note_id") for r in rs20]
        check(first20.get("ok") is True and [r.get("status") for r in first20.get("receipts", [])] == ["committed"] * 2
              and second20.get("ok") is True and [r.get("status") for r in rs20] == ["duplicate", "conflict", "committed"]
              and ids20 == ["n-777201", "n-777202", "n-777201", "n-777202", "n-777203"]
              and st20a is not None and st20a[2] == "规范正文" and st20b is not None
              and sql_rows("SELECT COUNT(*) FROM notes WHERE note_id LIKE 'n-0%'") [0][0] == 0,
              "X-20 note_id canonicalized (leading zeros; per-entry receipts, no storage error)",
              (first20.get("receipts"), second20.get("receipts"), ids20))
        print("  X-20 %.2fs" % (time.time() - t0))

        # ── X-21 n- 数值槽被占 / 溢出（复审 F-04 同因面）──
        t0 = time.time()
        ext21 = http("POST", "/api/fp/v1/import", {**env(cred_full), "attempt_id": "a-x21a", "operation_id": "x21-ext",
                                                  "on_conflict": "skip", "entries_json": json.dumps([
                                                      {"note_id": "ext-x21", "source_json": src_snapshot("book:ext1", "外部键"), "text": "外部键正文", "tags_json": "[]"}])})
        slot21 = sql_rows("SELECT legacy_id FROM notes WHERE note_id='ext-x21'")[0][0]
        taken21 = http("POST", "/api/fp/v1/import", {**env(cred_full), "attempt_id": "a-x21b", "operation_id": "x21-slot",
                                                    "on_conflict": "skip", "entries_json": json.dumps([
                                                        {"note_id": "n-%d" % slot21, "source_json": src_snapshot("book:ext1", "槽占用"), "text": "槽占用正文", "tags_json": "[]"},
                                                        {"note_id": "n-777301", "source_json": src_snapshot("book:ext1", "同批好"), "text": "同批好", "tags_json": "[]"}], ensure_ascii=False)})
        over21 = http("POST", "/api/fp/v1/import", {**env(cred_full), "attempt_id": "a-x21c", "operation_id": "x21-over", "on_conflict": "skip",
                                                   "entries_json": json.dumps([
                                                       {"note_id": "n-99999999999999999999", "source_json": src_snapshot("book:ext1", "溢出"), "text": "x", "tags_json": "[]"},
                                                       {"note_id": "n-999999999999999999999999999999999999999999", "source_json": src_snapshot("book:ext1", "溢出"), "text": "x", "tags_json": "[]"}])})
        rs21 = [r.get("status") for r in taken21.get("receipts", [])]
        over_codes = [r.get("status") for r in over21.get("receipts", [])]
        check(ext21.get("receipts", [{}])[0].get("status") == "committed" and taken21.get("ok") is True
              and rs21 == ["invalid", "committed"] and note_state("n-%d" % slot21) is None
              and over21.get("ok") is True and over_codes == ["invalid", "invalid"],
              "X-21 occupied n- slot / overflow numeric -> per-entry invalid (no whole rollback)",
              (ext21.get("receipts"), taken21.get("receipts"), over21.get("receipts")))
        print("  X-21 %.2fs" % (time.time() - t0))

        # ── X-22 LIKE 元字符按字面匹配（复审 F-05）──
        t0 = time.time()
        c22 = capture(cred_full, "book:ext1", "P22 元字符", "P22 100% done under_score [br] (par) !bang", "x22-cap")
        n22 = c22.get("note", {}).get("note_id", "")

        def sq(query, limit=100):
            return http("POST", "/api/fp/v1/search", {**env(cred_full), "query": query, "book_ids_json": "", "cursor": 0, "limit": limit})

        tot = lambda r: r.get("total")
        lit = {"%": 0, "_": 0, "P_": 0, "P%": 0, "100%": 1, "under_score": 1, "[br]": 1, "!": 1, "!%": 1, "!!": 0}
        oracle22 = sql_rows("SELECT COUNT(*) FROM notes WHERE state='active' AND book_id IN ('book:ext1','book:ext2') AND "
                            "(instr(title, ?) OR instr(body, ?) OR instr(tags_json, ?))", ("P22", "P22", "P22"))[0][0]
        got22 = {k: (sq(k).get("total"), sq(k).get("ok")) for k in lit}
        oracle_lit = {k: sql_rows("SELECT COUNT(*) FROM notes WHERE state='active' AND book_id IN ('book:ext1','book:ext2') AND "
                                  "(instr(lower(title), lower(?)) OR instr(lower(body), lower(?)) OR instr(lower(tags_json), lower(?)))",
                                  (k, k, k))[0][0] for k in lit}
        check(all(v[1] is True for v in got22.values()) and {k: v[0] for k, v in got22.items()} == oracle_lit
              and oracle_lit["100%"] == 1 and oracle_lit["under_score"] == 1 and oracle_lit["%"] == 1 and oracle_lit["_"] == 1
              and oracle_lit["P_"] == 0 and oracle_lit["!!"] == 0 and n22 != "",
              "X-22 LIKE metacharacters match literally (ESCAPE '!' vs instr oracle)",
              (got22, oracle_lit))
        print("  X-22 %.2fs" % (time.time() - t0))

        # ── X-23 search 越界 limit / 非数组 book_ids 具名拒绝（复审 F-05）──
        t0 = time.time()
        lim_codes = {}
        for lim in (-1, 101, 1000, 0):
            lim_codes[lim] = http("POST", "/api/fp/v1/search", {**env(cred_full), "query": "琥珀", "book_ids_json": "", "cursor": 0, "limit": lim})
        r0 = lim_codes.pop(0)
        bi_codes = [http("POST", "/api/fp/v1/search", {**env(cred_full), "query": "琥珀", "book_ids_json": bj, "cursor": 0, "limit": 10}).get("err_code")
                    for bj in ("5", "{}", "not json", "null", '["book:ext2", 5]', '[""]', '[true]')]
        check(lim_codes[-1].get("err_code") == "invalid_request" and lim_codes[101].get("err_code") == "invalid_request"
              and lim_codes[1000].get("err_code") == "invalid_request" and r0.get("ok") is True and r0.get("total", 0) > 0,
              "X-23 search limit out of range rejected (0 = default)", (r0.get("ok"), {k: v.get("err_code") for k, v in lim_codes.items()}))
        check(bi_codes == ["invalid_request"] * 7, "X-23b non-array / non-string book_ids_json rejected", bi_codes)
        print("  X-23 %.2fs" % (time.time() - t0))

        # ── X-15 / X-24 预览（纯函数隔离探针：一次启动，多输入读回） ──
        t0 = time.time()
        src = (ROOT / "src/front/components/fp_host.at").read_text(encoding="utf-8")
        fn_names = ["fp_preview_text", "fp_preview_inline", "fp_preview_unlink"]

        def extract(name):
            i = src.index("fn %s(" % name)
            start = src.rfind("\n\n", 0, i) + 1
            depth = 0
            j = src.index("{", i)
            k = j
            while k < len(src):
                if src[k] == "{":
                    depth += 1
                elif src[k] == "}":
                    depth -= 1
                    if depth == 0:
                        return src[start:k + 1]
                k += 1
            raise RuntimeError("unbalanced")

        probe = ARTIFACTS / "preview-probe"
        (probe / "src/back").mkdir(parents=True, exist_ok=True)
        (probe / "pac.at").write_text('name: "preview-probe"\nversion: "0.1.0"\nscene: "service"\n', encoding="utf-8")

        def as_pub(name, text):
            if ("pub fn %s(" % name) in text:
                return text
            return text.replace("fn %s(" % name, "pub fn %s(" % name, 1)
        (probe / "src/back/preview.at").write_text("\n\n".join(as_pub(n, extract(n)) for n in fn_names), encoding="utf-8")
        (probe / "src/back/api.at").write_text(
            'use auto.json\n'
            'use preview: fp_preview_text\n'
            '#[api(method = "GET", path = "/probe/preview")]\n'
            'pub fn preview() str {\n'
            '    let parts = fs.read_text("probe.txt").split("@@SEP@@")\n'
            '    var n int = parts.len()\n'
            '    var out str = "["\n'
            '    for i in 0..n {\n'
            '        if i > 0 {\n'
            '            out = out + ","\n'
            '        }\n'
            '        out = out + json.encode(fp_preview_text(parts[i]))\n'
            '    }\n'
            '    return out + "]"\n'
            '}\n', encoding="utf-8")
        pv15 = ("**bold** and *it* and `code`\n> quoted\n- item\n"
                "```\nscript()\n```\n[link](http://example.com/x) ![alt](http://example.com/a.png)\n"
                "<script>alert(1)</script>")
        pv_tail = "x[" * 70 + "TAIL 尾巴"
        pv_links = "[a](b) " * 70 + "TAIL"
        pv_many = "[a](b)" * 5000 + " 结论：这是笔记的最后一句"
        pv_ctl = "x[" * 63 + "TAIL 尾巴"
        inputs15 = [pv15, pv_tail, pv_links, pv_many, pv_ctl]
        # 输入以分隔行切分（VM 正常模式禁 null 字面量，不走 JSON 数组解析）。
        (probe / "probe.txt").write_text("\n@@SEP@@\n".join(inputs15), encoding="utf-8")
        penv = dict(os.environ)
        penv.update(roots)
        plog = open(run_dir / "preview.log", "w", encoding="utf-8")
        pproc = subprocess.Popen([os.environ.get("AUTO_EXE", "auto"), "service", "--server", "vm", "-B", "17894"],
                                 cwd=str(probe), env=penv, stdout=plog, stderr=subprocess.STDOUT,
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        t_setup = time.time()
        outs = None
        t1 = time.time()
        while time.time() - t1 < 150:
            try:
                with urllib.request.urlopen("http://127.0.0.1:17894/probe/preview", timeout=5) as r:
                    raw15 = r.read().decode()
                val15 = json.loads(raw15)
                for _ in range(2):
                    if isinstance(val15, str):
                        val15 = json.loads(val15)
                if isinstance(val15, list) and len(val15) == len(inputs15):
                    outs = val15
                    break
            except Exception:
                pass
            time.sleep(0.5)
        kill_tree(pproc)
        plog.close()
        print("  X-15/X-24 setup %.1fs（探针工程编译/启动，单列；两用例共用）" % (time.time() - t_setup))
        t15 = time.time()
        got = outs[0] if outs else ""
        ok_prev = ("bold" in got and "**" not in got and "*it*" not in got and "`" not in got
                   and "quoted" in got and "link" in got and "http" not in got
                   and "<script>alert(1)</script>" in got)
        check(ok_prev, "X-15 preview whitelist (no markers/urls, html stays text)", repr(got)[:260])
        print("  X-15 %.2fs" % (time.time() - t15))

        # ── X-24 预览不丢尾（复审 F-07）：>64 个记号后的文本必须保留 ──
        t0 = time.time()
        o_tail, o_links, o_many, o_ctl = (outs[1], outs[2], outs[3], outs[4]) if outs else ("", "", "", "")
        check(outs is not None and o_tail.count("x[") == 70 and o_tail.endswith("TAIL 尾巴")
              and o_links.count("a") == 70 and o_links.endswith("TAIL") and "](b)" not in o_links
              and o_many.endswith(" 结论：这是笔记的最后一句") and o_many.count("a") == 5000
              and o_ctl.endswith("TAIL 尾巴"),
              "X-24 preview keeps text after 64 marks (no silent truncation)",
              (repr(o_tail)[-60:], repr(o_links)[-40:], repr(o_many)[-40:]))
        print("  X-24 %.2fs" % (time.time() - t0))

        # ── X-16 旧客户端零回归 ──
        t0 = time.time()
        h = http("GET", "/api/health")
        l2 = http("POST", "/api/fp/v1/list", {**env(cred_old), "book_id": "book:ext1", "cursor": 0, "limit": 5})
        upd = http("POST", "/api/fp/v1/update", {**env(cred_old), "attempt_id": "a-x16", "note_id": n1,
                                                 "expected_revision": 2, "text": "更新正文", "operation_id": "x16-upd"})
        rc = http("POST", "/api/fp/v1/receipt", {**env(cred_old), "operation_id": "x16-upd"})
        bad_src = http("POST", "/api/fp/v1/capture", {
            "cred": cred_old, "interface_version": IF_V1, "attempt_id": "a-x16b", "operation_id": "x16-badsrc",
            "source_json": json.dumps({"book_id": "book:ext1", "source_hash": secrets.token_hex(32), "title": "t", "author": "a",
                                       "quote": "q", "locator": {"kind": "k", "value": "v"}, "chapter": 1,
                                       "extra": "x"}), "text": "x"})
        bad_ver = http("POST", "/api/fp/v1/search", {**env(cred_full), "interface_version": "notes.fpack/2", "query": "x",
                                                    "book_ids_json": "", "cursor": 0, "limit": 1})
        check(h.get("interface") == IF_V1 and l2.get("ok") and upd.get("ok") and rc.get("status") == "committed"
              and bad_src.get("err_code") == "invalid_request" and bad_ver.get("err_code") == "unsupported_version",
              "X-16 old endpoints + version/closed-set zero regression",
              (h, l2.get("ok"), upd.get("ok"), rc.get("status"), bad_src.get("err_code"), bad_ver.get("err_code")))
        print("  X-16 %.2fs" % (time.time() - t0))
    finally:
        kill_tree(proc)
        log_f.close()
        if not args.keep and not FAIL:
            pass

    print("\nTOTAL PASS=%d FAIL=%d  artifacts=%s" % (len(PASS), len(FAIL), run_dir))
    return 0 if not FAIL else 1


if __name__ == "__main__":
    sys.exit(main())