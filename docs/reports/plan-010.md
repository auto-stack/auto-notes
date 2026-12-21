# NOTES-010 · 交付报告（M3 C03 · Notes 同版服务、中文编辑与重开恢复）

- **状态**：Spark 端已完成并归档（6/6，`archived`，revision 2）
- **计划**：[PLAN-010](../plans/archived/010-m3-notes-installed-recovery.md)
- **仓库 / 分支**：`/home/zpm/autostack/auto-notes` · `main`
- **源码与基线**：`base_commit` `71c4b2633e6d1f3da5d54fa20c44a8e3eee7403e`（`src` 树 `afcf38d5ba12cb66ff76d4efc0b9b97ce2eac6e2`）；测试提交 `ed43281`；Spark 真窗记录 `130a81a`、`7448693`、`56d8e67`；T-04 复核 `37394c020c368f23ad09fe818fb7a64c3a0ca7ac`（**零产品源码改动**）
- **独立复审**：[plan-010.md](../reviews/plan-010.md) — **`pass`**（0 项阻断发现，复审代理 `db639758-924c-4fa8-9fcf-aede2da70828`）
- **规范增量（`SD-01`）**：沿用 [standalone-runtime.md](../specs/notes/standalone-runtime.md)，无需变更公共合同

## 1. 交付范围与候选身份（OS-106 D04 交接输入）

| 项 | 值 / 摘要 |
|---|---|
| 产品源 | `auto-notes` `main` `56d8e67` / `37394c0`（`src` 树 `afcf38d5ba12cb66ff76d4efc0b9b97ce2eac6e2`，`source-manifest` 28 行 `330c26a2…`；比 OS 现 pin `78d2b4a` 多 `sidebar.at` 与 `fp_editor.at` 两项修复） |
| 候选 A2R 包（Spark ARM64 开发包） | `autonix-notes` ELF `4b091bcb994c6aa6845d86faab1e4af755dda6a0ab818c6c2d0ab696e4d720ee`；`package-manifest.json` `836eac88a908f6634a15256115dfd50fae2bdf0025879dfbeff0a35136ed2299`（`services: []`）；`notes.release.json` `fb43c252af6659a2a7d0c180d7657cc87fe57e4c08a577a6546cd98d6860fc05`（`spark-arm64-dev-unsigned`） |
| 独立 HTTP 服务 / 编辑器驱动 | `auto-notes-de322d40-back` `5d9a89bd2650e7fae1ea5c5e806239ac10d9d7eaad08d4f491d392123413bda9`；`spark-editor-test` `e83f2b54655ef055deea664278da1d54e982e4eda98a3b313eb6af9c2ff9b040` |
| 固定工具链 | `auto-ui@c2234fef024b16a32e615615f80cc63ced8b63bc`、`auto-lang@6fa63e219dfdfcbc88a9a9011cb82c95f01eddeb`、`auto-man@664b9adc64e0fd4661a1d76222cf9c3a53658d07`（注：`auto-ui@a084f296` 与 `d613af87` 仍存在 `notes_store.at` E0277/E0599 代码生成问题，`rust_ui.rs` 未变） |
| 数据根与服务拓扑 | 启动器对 Notes 注入 `NOTES_DATA_DIR=$XDG_DATA_HOME/autoos/notes`（库 `autoos/notes/inbox.db`），不读历史 `auto-notes/data`；A2R 包内嵌仓储（`services` 为空），独立 HTTP 服务（17819）供 FP 宿主与资产上传 |
| 动态依赖 | `libssl.so.3`、`libcrypto.so.3`、`libgcc_s.so.1`、`libm.so.6`、`libc.so.6` |

## 2. Spark 验证结果

### 四格真窗矩阵（Spark Linux ARM64，X11 `:1`，IBus 拼音，1900×1300，会话 9776 活动未锁）

| 格 | 数据目录 | 总耗时 | 实库终态 | 清理 |
|---|---|---:|---|---|
| `a2r-independent` | 显式目录 | `135.135s` | `(1, 4, '中文', '青山绿水\n溪流')` + 4 回执 | `rq_listeners: []`, `mine_left: []` |
| `a2r-rq` | XDG 默认 | `135.988s` | `(1, 4, '中文', '青山绿水\n溪流')` + 4 回执 | `rq_listeners: []`, `mine_left: []` |
| `av-independent` | 显式目录 | `225.294s` | `(1, 4, '中文', '青山绿水\n溪流')` + 4 回执 | `rq_listeners: []`, `mine_left: []` |
| `av-rq` | XDG 默认 | `231.634s` | `(1, 4, '中文', '青山绿水\n溪流')` + 4 回执 | `rq_listeners: []`, `mine_left: []` |

- 四格均完成：新建第 1 版 → 标题 `zhongwen` Escape 取消后输入提交「中文」→ 正文「青山」存第 2 版 → 「青山绿水」拒写保护草稿与 rev 2（`Unsaved changes` / `Save failed. Retry or discard.` / `Discard`）→ 恢复权限单次重试存第 3 版 → 追加「溪流」存第 4 版 → 重开读回与搜索命中/未命中/恢复。
- **截图精述**：`a2r-independent` 与 `av-independent` 的 `g1-title-preedit.png` 可见内联预编辑 `中文`，但 `g1-title-cancelled.png` 截屏时像素未重绘清除（与 preedit 同哈希）；`a2r-rq` 与 `av-rq` 的 `g1-title-preedit.png` 截得空白标题栏（未绘出内联预编辑帧），`av-rq` 取消帧仅见光标闪烁差异。四格功能性 Escape 取消均已由最终实库标题为 `中文` 而非 `中文中文` 证实。

### V-04 冻结无头脚本重放（`T-04`，预建产物，零编译）

| 脚本 / 用例 | 结果 | 耗时 |
|---|---|---:|
| `unittest discover -s tests/basic -p test_spark_notes.py -v` | **6/6 OK** | `0.002s` |
| `verify_spark_notes.py --mode override` / `xdg` | **PASS / PASS** | `0.459s` / `0.454s` |
| `verify_spark_roots.py` | **PASS**（4 库隔离，历史目录空） | `0.532s` |
| `verify_spark_editor.py --mode override` / `xdg` | **PASS / PASS**（rev 4） | `0.774s` / `0.762s` |
| `verify_spark_stale.py --case stale` | **PASS**（两次 `conflict:true` 保稿，`DiscardDraft` 后升 rev 3） | `0.856s` |
| `verify_spark_stale.py --case revision` | **PASS**（`revision_conflict`，库停 rev 2） | `0.222s` |
| `verify_spark_stale.py --case lock` | **PASS**（`second_writer`，含 SQLite `busy_timeout`） | `5.232s` |
| `verify_spark_stale.py --case attachment` | **PASS**（`青山.txt` 对象 `7befc59c…`，正文保持 rev 1，独立 `asset_attach` rev 0） | `0.354s` |

复测后零残留 Notes 进程、零监听 `17819` 端口、零残留 unix socket。

## 3. 已知限制与跨仓交接

| 责任方 / 键 | 范围 |
|---|---|
| `auto-ui` / `auto-notes` | ① `auto-ui@a084f296` / `d613af87` 仍存在 `notes_store.at` E0277/E0599 代码生成问题；② A2R FeaturePack 组件（`FpNoteEditor`、`FpWorkItemsPanel`、`NotesWidget`）因空本地臂 `msg` prop 不发出回调（`fpprobe.out` 已复核）。 |
| 未验功能 | 双窗隔离、Quick card 附件真窗交互、主题整窗换色、剪贴板/拖放/文件对话框。 |
| `C03-A`（`UI-261`、`OS-106 D04`、`OS-107 C02`、`OS-109 J02`） | Aunix x86-64 安装态镜像集成、四格与物理输入/文件服务验证；x86-64 须重新编译，Spark ARM64 包仅作对照。 |
| `S5b-K`（`OS-105`） | Spark KVM/QEMU Aunix ARM64 来宾验收。 |

## 4. 清理与约束

- 零临时工作树；`auto-notes` 主检出干净无软链。
- 仓外材料 `/home/zpm/autostack/plan-artifacts/plan-010/auto-notes/` 在核对零无关残留与符号链接后按归档流程回收，并更新 `/home/zpm/autostack/plan-artifacts/.retention/policy.json`。
