#!/usr/bin/env python3
"""verify_featurepack_extensions.py — NOTES-008 服务面永久验证入口（X-01～X-16）。

用法（auto-notes 仓根）：
    python tests/basic/verify_featurepack_extensions.py [--service-exe <notes-back.exe>] [--keep]

约定（NOTES-008 §6）：隔离数据目录/端口、只回收自有 PID；断言失败非零返回；
检索 oracle = 直读同一隔离 SQLite（不经被测接口）。每用例 ≤10 秒（启动/准备单列）。
前置：已构建的后端（debug 优先；未给则回退 `auto service --server rust`）。
原始日志：D:/autostack/plan-artifacts/notes-008/。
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
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.resolve().parents[1]
ARTIFACTS = Path(os.environ.get("NOTES008_ARTIFACTS", "D:/autostack/plan-artifacts/notes-008"))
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


def find_prepared_exe():
    root = Path("D:/autostack/auto-lang/target/generated-consumers")
    cands = sorted(root.glob("*/debug/auto-notes-*-back.exe"), key=lambda p: p.stat().st_mtime, reverse=True)
    return str(cands[0]) if cands else ""


def spawn(service_exe, data_dir, policy, log_path):
    env = dict(os.environ)
    env["NOTES_DATA_DIR"] = str(data_dir)
    env["NOTES_TEST_MODE"] = "1"
    env["AUTO_ALLOW_PARTIAL_DB"] = "1"
    env["NOTES_FP_POLICY"] = str(policy)
    env["AUTO_HTTP_PORT"] = str(PORT)
    log_f = open(log_path, "w", encoding="utf-8")
    if service_exe:
        proc = subprocess.Popen([service_exe], cwd=str(ROOT), env=env, stdout=log_f, stderr=subprocess.STDOUT,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    else:
        exe = os.environ.get("AUTO_EXE", "auto")
        proc = subprocess.Popen([exe, "service", "--server", "rust", "-B", str(PORT)], cwd=str(ROOT), env=env,
                                stdout=log_f, stderr=subprocess.STDOUT,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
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

    svc = args.service_exe or find_prepared_exe()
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
        st = note_state(n1)
        check(tg.get("ok") and tg["note"]["tags"] == ["重点", "待查", "甲"] and g["note"]["tags"] == ["重点", "待查", "甲"]
              and bad.get("err_code") == "invalid_request" and st[1] == 2 and json.loads(st[3]) == ["重点", "待查", "甲"],
              "X-06 tags write/read/limit(+zero write)", (tg.get("note", {}).get("tags"), bad.get("err_code"), st))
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
        check(sts == ["invalid"] * 4 and not written, "X-10 forged sources rejected (zero write)", (imp.get("receipts"), written))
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
        d2 = http("POST", "/api/fp/v1/delete", {**env(cred_full), "attempt_id": "a-x12b", "note_id": n2, "expected_revision": d1["receipt"]["revision"], "operation_id": "x12-del2"})
        stale = http("POST", "/api/fp/v1/restore", {**env(cred_full), "attempt_id": "a-x12c", "note_id": n2, "expected_revision": 1, "operation_id": "x12-res-stale"})
        rs = http("POST", "/api/fp/v1/restore", {**env(cred_full), "attempt_id": "a-x12d", "note_id": n2, "expected_revision": d1["receipt"]["revision"], "operation_id": "x12-res"})
        check(d1.get("ok") and d1["note"]["state"] == "trashed" and all(i["note_id"] != n2 for i in lst.get("items", []))
              and d2.get("receipt", {}).get("status") == "duplicate" and stale.get("err_code") == "revision_conflict"
              and rs.get("ok") and rs["note"]["state"] == "active",
              "X-12 delete/restore (+duplicate, stale rev)", (d1.get("receipt"), d2.get("receipt"), stale.get("err_code"), rs.get("note", {}).get("state")))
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

        # ── X-15 预览白名单（纯函数隔离探针） ──
        t0 = time.time()
        src = (ROOT / "src/front/components/fp_host.at").read_text(encoding="utf-8")
        fn_names = ["fp_preview_text", "fp_preview_inline", "fp_preview_unlink"]

        def extract(name):
            i = src.index("fn %s(" % name)
            d = src.rfind("///", 0, i)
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

        # 探针工程固定在稳定路径：编译缓存跨运行复用（准备/启动属 setup，单列计时）。
        probe = ARTIFACTS / "preview-probe"
        (probe / "src/back").mkdir(parents=True, exist_ok=True)
        (probe / "pac.at").write_text('name: "preview-probe"\nversion: "0.1.0"\nscene: "service"\n', encoding="utf-8")
        def as_pub(name, text):
            if ("pub fn %s(" % name) in text:
                return text
            return text.replace("fn %s(" % name, "pub fn %s(" % name, 1)
        (probe / "src/back/preview.at").write_text("\n\n".join(as_pub(n, extract(n)) for n in fn_names), encoding="utf-8")
        (probe / "src/back/api.at").write_text(
            'use preview: fp_preview_text\n#[api(method = "GET", path = "/probe/preview")]\n'
            'pub fn preview() str {\n    let t str = fs.read_text("probe.txt")\n    return fp_preview_text(t)\n}\n', encoding="utf-8")
        (probe / "probe.txt").write_text(
            "**bold** and *it* and `code`\n> quoted\n- item\n"
            "```\nscript()\n```\n[link](http://example.com/x) ![alt](http://example.com/a.png)\n"
            "<script>alert(1)</script>", encoding="utf-8")
        penv = dict(os.environ)
        for k, v in (("AUTO_LANG_ROOT", "D:/autostack/auto-lang"), ("AUTO_MAN_ROOT", "D:/autostack/auto-man"),
                     ("AUTO_DOWN_ROOT", "D:/autostack/auto-down"), ("AUTO_UI_ROOT", "D:/autostack/auto-ui"),
                     ("AUTO_WEB_ROOT", "D:/autostack/auto-web")):
            penv[k] = v
        plog = open(run_dir / "preview.log", "w", encoding="utf-8")
        pproc = subprocess.Popen([os.environ.get("AUTO_EXE", "auto"), "service", "--server", "vm", "-B", "17894"],
                                 cwd=str(probe), env=penv, stdout=plog, stderr=subprocess.STDOUT,
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        t_setup = time.time()
        got = ""
        t1 = time.time()
        while time.time() - t1 < 150:
            try:
                with urllib.request.urlopen("http://127.0.0.1:17894/probe/preview", timeout=5) as r:
                    got = json.loads(r.read().decode())
                    # 端点返回 str：框架只包一层，json.loads 一次即得预览文本。
                    break
            except Exception:
                time.sleep(0.5)
        kill_tree(pproc)
        plog.close()
        print("  X-15 setup %.1fs（探针工程编译/启动，单列）" % (time.time() - t_setup))
        t0 = time.time()
        got = got if isinstance(got, str) else str(got)
        ok_prev = ("bold" in got and "**" not in got and "*it*" not in got and "`" not in got
                   and "quoted" in got and "link" in got and "http" not in got
                   and "<script>alert(1)</script>" in got)
        check(ok_prev, "X-15 preview whitelist (no markers/urls, html stays text)", repr(got)[:260])
        print("  X-15 %.2fs" % (time.time() - t0))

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