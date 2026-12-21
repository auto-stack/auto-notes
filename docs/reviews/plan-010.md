# NOTES-010 r2 独立复审

**结论为通过（`pass`）。** 2026-12-21，`plan_revision: 2`，`review_scope: final`。独立只读复审子代理（`db639758-924c-4fa8-9fcf-aede2da70828`）未参与实现，未修改任何文件，未运行编译或开窗，基于冻结提交、脚本源码、原始 SQLite 库、截图、日志与摘要进行独立核验。

## 冻结范围

- 计划：[PLAN-010](../plans/archived/010-m3-notes-installed-recovery.md)（r2）
- 仓库 / 分支：`/home/zpm/autostack/auto-notes` · `main`
- `base_commit`：`71c4b2633e6d1f3da5d54fa20c44a8e3eee7403e`
- `prior_commit`：`56d8e67df254ae509e2e7868c89096feb0770ff6`
- `reviewed_commit`：`37394c020c368f23ad09fe818fb7a64c3a0ca7ac`（仅更新计划文档；`HEAD:src == 71c4b26:src == afcf38d5ba12cb66ff76d4efc0b9b97ce2eac6e2`）
- `git diff --stat 71c4b26..37394c0`：6 个文件（`docs/guides/spark-notes.md`、`docs/plans/010-m3-notes-installed-recovery.md`、`tests/basic/{test_spark_notes,verify_spark_notes,verify_spark_roots,verify_spark_stale}.py`），`+459 / -18`，**零产品源码改动**，`git diff --check` 退出 0，脚本内无隐式 `cargo`/`rustc`/`auto build`。

## AC-01～AC-05 核验矩阵

| 验收项 | 结果 | 独立核验 |
|---|---|---|
| **AC-01**（V-01 来源、入口、依赖、拒绝） | **通过** | `HEAD:src` 与 `71c4b26:src` 同为 `afcf38d5…`；`auto-os` `apps/auto-notes` gitlink 为 `78d2b4a77a9a604708bd6cd4eeda03ebf69538b2`。`source-manifest-verified.txt` 28 行；复算候选与工具 SHA-256 与 §9 一致：`autonix-notes` `4b091bcb…`、`package-manifest.json` `836eac88…`（`services: []`、`arch: aarch64`、`engine: a2r`）、`notes.release.json` `fb43c252…`（`spark-arm64-dev-unsigned`）、服务 `5d9a89bd…`、编辑器驱动 `e83f2b54…`。独立确认 `auto-ui` `a084f296..d613af87` 中 `rust_ui.rs` 零变更、`ui_gen/rust.rs` 仅含 `dacbe4d7`（`json!`），`&String == String` / `tg.as_str()` 问题未改。 |
| **AC-02**（V-02 四格中文、搜索、附件、焦点） | **通过（含截图精述注记）** | 四格 `live/*/events-*.json`（`a2r-independent` `135.135s`、`a2r-rq` `135.988s`、`av-independent` `225.294s`、`av-rq` `231.634s`）各 56 事件、17 PNG。四份实库均只读确认 `[(1, 4, '中文', '青山绿水\n溪流')]` 与 4 条回执（`ui-new-1`、`ui-edit-2`、`ui-upd-3`、`ui-edit-4`）。功能上四格 Escape 取消均成立（最终标题为 `中文` 而非 `中文中文`）。附件（`青山.txt`）由 `r2-verify-151644/attachment2` 核实（正文保持 rev 1，独立 `asset_attach` rev 0 `ui-asset:spark-text`，对象 SHA-256 `7befc59c…`）。 |
| **AC-03**（V-03/04 拒写保护、恢复、回收） | **通过** | `av-rq/shots/g1-refused.png` 清晰显示 `Unsaved changes`、`Save failed. Retry or discard.` 与 `Discard`。四格事件摘要均 `rq_listeners: []`、`mine_left: []`、`login: ["9776", "active"]`、无残留子进程与窗口。`r2-verify-151644/` 下 9 个子目录均只读核实：`roots`（4 库隔离，历史目录空）、`stale2`（两次 `conflict:true, dirty:true, revision:1` 后 `DiscardDraft` 升版至 rev 3）、`lock2`（`err=second_writer`，库停 rev 2）、`revision2`（rev 2）、`attachment2`、`ed-{override,xdg}2`（rev 4）、`svc-{override,xdg}`（rev 3 + `asset_attach`）。 |
| **AC-04**（review） | **通过** | 本独立复审完成。全部新增无头用例耗时 `0.002s`～`5.232s`（均 ≤10s，`lock` 主要为 SQLite `busy_timeout`），无隐式构建；反控（含 `test_contending_writer_must_not_commit`）核验通过。 |
| **AC-05**（merge） | **由 T-06 执行** | 报告、归档与材料清理。 |

## 发现与非阻断注记

**零项阻断发现。**

1. **截图精述注记（须如实写入交付报告）**：
   - `a2r-independent` 与 `av-independent` 的 `g1-title-preedit.png` 可见内联预编辑 `中文`，但 `g1-title-cancelled.png` 与其逐字节相同（`e4869e93351cf771`、`6261d231b446f523`），截屏时刻预编辑像素尚未重绘清除。
   - `a2r-rq` 与 `av-rq` 的 `g1-title-preedit.png`（`68dc79e516a86d15`、`fdec66a4d827e5b4`）截得空白标题栏（未绘出内联预编辑帧）；`a2r-rq/shots/g1-title-cancelled.png` 逐字节相同，`av-rq/shots/g1-title-cancelled.png`（`ee2752ebf5a4faa3`）仅光标闪烁差异。
   - 四格功能性 Escape 取消均已由最终实库标题 `中文` 证实；交付报告应准确区分“功能取消已证”与“截屏帧像素未显式捕捉清零”。
2. **A2R FeaturePack 组件回调**：`fpprobe.out` 独立确认对照 `NavTree.SetAccent` 发出 `on_set_accent`，而 `FpNoteEditor.{DraftEditInput,SubmitText,Rebase}`、`FpWorkItemsPanel.{Close,Create,OpenTodo,Retry}`、`NotesWidget.SubmitText` 均 `callbacks=[]`。
3. **工具链固定**：`auto-ui@a084f296` / `d613af87` 仍未修复 `notes_store.at` 的 E0277/E0599 代码生成问题；Spark 候选保持固定在 `auto-ui@c2234fef`。
4. **未验与交接边界**：双窗隔离、Quick card 附件真窗交互、主题整窗换色、剪贴板/拖放/文件对话框保持未验；`C03-A` / `OS-106 D04` / `OS-107` / `OS-109` 与 `S5b-K`（`OS-105`）按 r2 分工交下游执行。
5. **基线文字注记**：§9 T-04 基线记为 `56d8e67df254ae509e2e7868c89096feb0770ff6`（T-04 记录前提交）；`HEAD` `37394c020c368f23ad09fe818fb7a64c3a0ca7ac` 为纯文档提交。

## 规范增量（`SD-01`）

核查 `docs/specs/notes/standalone-runtime.md`：**无需变更公共合同**，`supersedes_spec_components` / `new_spec_components` / `touched_goals` 保持为空。
