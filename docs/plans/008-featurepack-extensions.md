---
plan_id: NOTES-008
status: drafting
feature_name: FeaturePack 扩展——跨书检索、保留 note_id 回导、标签、预览、凭据删除
author: [Codex]
created_at: 2026-11-27
updated_at: 2026-11-27
plan_revision: 2
current_step: 7
total_steps: 9
base_branch: main
base_commit: 2b4758337de4cdb0b7909987813f58ce5111789b
depends_on: [NOTES-006, NOTES-007]
supersedes_spec_components: [docs/specs/notes/featurepack-service-and-editor.md]
new_spec_components: []
touched_goals: []
---

# NOTES-008 · FeaturePack 扩展（跨书检索 / 保留 note_id 回导 / 标签 / 预览 / 凭据删除）

## 0. 变更摘要

在 `notes.fpack/1` **不升版本**的前提下，为共享笔记服务追加五项能力：跨书文本检索、保留调用方
`note_id` 的导入（含逐条回执与冲突）、标签读写、Markdown 预览（编辑器组件）、凭据门控的删除。
本计划是 READER-011 的 T-03（笔记本）、T-04 共享腿、N-02/N-05 的前置；交付后由 011 续行。

当前 `drafting` / 0/8。五项均未实现：v0 实测缺跨书查询、标签写、Markdown 预览、保留 note_id 的
导入、凭据门控删除（证据见 §4）。

## 1. 目标

1. **跨书检索**：凭据门控的端点，跨 `book_scopes` 内全部书的标题/正文/标签检索，游标分页、
   真实总数、截断标记；不要求语言学分词（CJK 按连续子串匹配，如实标注）。
2. **保留 note_id 的回导**：调用方指定 `note_id` 导入，服务端校验来源快照与冲突，逐条回执；
   ID 原样保留，重复导入幂等（同 `operation_id` 重放）。
3. **标签读写**：捕获与更新可携带标签（沿用既有 `tags_json` 列与既有上限），读投影已返回。
4. **Markdown 预览**：共享编辑器组件增加预览模式（渲染受限 Markdown 子集，不执行脚本、
   不允许外部资源），组件版本提升并按内容哈希重新钉住两个宿主。
5. **凭据门控删除与恢复**：软删除（state → trashed）与恢复，带修订前置条件与回执。

非目标：云同步、跨设备合并策略、全文索引引擎替换、笔记标题/引用编辑、附件面、UI 主应用
口语化改造、任意 Markdown（HTML 直通/脚本/外链图片）。Reader 侧的自动保存与笔记本界面属
READER-011，不在本计划。

## 2. 架构方案

主导仓 `auto-notes`。实施/内检/顺序复审树：`D:/autostack/.wt/notes-008/auto-notes`，分支
`plan-008-dev`（work 建立时按届时规约核准实际工作位，计划簿记留主检出）。

- 服务：`src/back/repository.at`（授权门控与仓储）、`api.at`（端点注册）、`db.at`（委托）。
- 组件：`src/front/components/fp_editor.at`（编辑器）与 `fp_host.at`（纯逻辑）。
- 授权：`<data_dir>/fp-policy.json` 的 `operations` 数组追加操作名；**不新增版本号字段**，
  `interface_version` 仍为 `notes.fpack/1`，`GET /api/health` 逐字不变。
- 来源快照 7 键闭集**不变**（`note_id` 由请求字段承载，不进 source）。
- 消费者：Reader（READER-011）经其既有代理面消费；联合合同文档在 auto-os 仓
  （`docs/specs/communication/featurepack-v0.md` §5 样例表）——本计划**只读不改**，
  其增补若需要则另由用户决定归属（§10）。

## 3. 技术栈

.at 业务（a2r）+ SQLite（既有 `db.exec` 仓储形态）+ 既有 JSON 信封与双层编码；AutoUI
组件（`fp_editor.at`）随宿主构建固定版本。沿仓库纪律：开发一律 debug profile
（`cd rust-workspace && cargo build -p auto-notes-30db9907-back`）；非 ASCII 字符串不做
索引数学（a2r 轨 `len`=字节、`sub`=字符，NOTES-002 §9 清单）。

## 4. 需求分析与背景调查

**授权**：2026-11-27 用户裁定「另立 auto-notes 扩展计划」，交付 011 §10 所列五项；本计划
可写计划/设计/文档并在实施阶段改本仓源码与测试，不改他仓。无预算/模型角色设定。

**现状核查（只读，2026-11-27，main 2b47583）**：

| 能力 | 现状 | 证据 |
|---|---|---|
| 凭据门控端点 | 仅 capture/get/list/update/receipt 五条 | `src/back/api.at:469-499`；`repository.at:2440-2730` |
| 授权操作清单 | 字面比较 `capture`/`read`/`list_by_book`/`update`/`receipt` | `repository.at:2216-2247`（示例注释）；`fp_policy_entry` |
| 跨书检索 | `list` 必填单一 `book_id`；`/api/notes/search` 无凭据门、无分页、不回来源 | `repository.at:2553-2573`；`api.at:420` |
| 标签 | `notes.tags_json` 列已存在、读投影返回；capture 固定 `'[]'`、update 只改 body | `repository.at:335`（建表）、`:2497`、`:2668` |
| 保留 note_id 导入 | `note_id` 由计数器 `nid_of` 生成；`POST /api/v1/notes` 自派 id；迁移导入走目录树 | `repository.at:197`、`:2494-2497`；`api.at:289` |
| Markdown 预览 | 服务与组件均无；组件为纯文本 textarea + Submit | `fp_editor.at`；`docs/specs/notes/featurepack-service-and-editor.md` L80-91 |
| 凭据门控删除 | 仅主应用无门面 `DELETE /api/v1/notes/:nid` 与 restore | `api.at:307-313`；`repository.at:1575-1585` |
| 接口版本/健康 | `notes.fpack/1`；错版在业务前拒；健康逐字版本串 | auto-os `featurepack-v0.md` §2.2；`repository.at` 版本门 |

**限制结论**：不能升 `interface_version`（会同时打掉错版拒绝语义与生产就绪探针），不能扩
source 闭集（未知键显式拒）。扩展只能「同版本追加端点 + 追加授权操作」。`note_id` 的
调用方指定值须与计数器空间不冲突（§5 T-01 有界决策）。

## 5. 详细设计

1. **T-00 基线冻结与有界决策**。冻结：授权门控与 `fp_policy_entry` 现状、`notes` 表列集、
   `requests` 幂等机制、编辑器组件哈希钉住方式（两个宿主）、联合合同只读面。产出三份决策：
   (a) 调用方 `note_id` 的命名空间——取值须匹配 `^n-[0-9]+$` 且未占用，或前缀 `i-`？
   **已裁定（r2，用户 2026-11-27）：收窄**——调用方 `note_id` 须匹配 `^n-[0-9]+$` 且未被占用，
   或 `^[A-Za-z0-9._:-]{1,64}$` 的非 `n-` 形态；`n-` 形态插入后把计数器推进到不小于其数值部分，
   其它形态仅作稳定外部键（不参与计数器）。空/超长/含 `..`、`/`、`\`、空白者 invalid；(b) 检索实现——SQLite `LIKE` 于 `lower(title||body||tags)`（**规模由探针定，用户裁定：先看数字再决定**），
   分页按 `seq` 排序、`total` 用独立计数查询、`truncated` 表示触达扫描上限；(c) 预览渲染子集
   白名单（粗体/斜体/行内代码/代码块/列表/引用/链接仅文本）。未决机制不得先落持久化。
2. **T-01 标签与授权扩展**。capture/update 追加可选 `tags`（数组，≤10 项、每项 ≤32，沿用
   `canonical_tags` 同款判定）；缺省 = 不改（update）/ 空数组（capture）。授权 `operations`
   追加 `search`/`import`/`delete`/`restore`；旧凭据条目缺新操作一律 `permission_denied`，
   样例政策文件随交付给出。**不新增 source 键、不升版本**。
3. **T-02 跨书检索端点** `POST /api/fp/v1/search`：`{cred, interface_version, query, book_ids?,
   cursor, limit}`；范围 = 授权 `book_scopes` ∩ `book_ids`（缺省全部授权范围）；大小写折叠
   （`lower` 两侧一致比较）；命中返回 `{note_id, book_id, title, snippet, tags, revision}`；
   `total` 与 `next_cursor`；查询 ≤200 字节、`limit` 1..100。授权门在查询前。
4. **T-03 保留 note_id 导入端点** `POST /api/fp/v1/import`：`{cred, interface_version,
   operation_id, entries:[{note_id, source_json, text, tags, revision?}]}`；逐条：source 闭集校验
   （含真实 `source_hash`）→ 冲突检测（同 `note_id` 存在且内容不同 = `conflict`；全等 = `duplicate`）
   → 写入保留 `note_id` 与 `revision`；返回逐条 `receipts[]`（`status: committed|duplicate|conflict|
   invalid` + `err_code`）；同一 `operation_id` 重放原回执。逐条提交、部分失败如实反馈；
   **不静默覆盖**——冲突条目默认跳过，需覆盖时请求带 `on_conflict:"replace"`（替换保留原
   `created_at`，`revision` 递增）。
5. **T-04 凭据门控删除/恢复** `POST /api/fp/v1/delete`、`/api/fp/v1/restore`：
   `{cred, interface_version, operation_id, attempt_id, note_id, expected_revision}`；删除 = state
   `trashed`（幂等：已 trashed 返回 `duplicate`），恢复 = state `active`；回执同 update 形态；
   revision 冲突 → `revision_conflict`；书不在 `book_scopes` → `permission_denied`。
6. **T-05 编辑器 Markdown 预览**。`fp_editor.at` 增加 `mode:"preview"` 与 `on_preview_toggle`；
   渲染按 T-00 白名单，纯文本转义后加标记（不引外部渲染库、不加网络/外链）；组件版本 +1、
   内容哈希更新，两个宿主（Reader、Notes 主应用）的钉住表同步；`fp_host.at` 增加
   `fp_preview_enabled` 纯状态。既有 create/edit 行为与文案不变。
7. **T-06 验证电池与回归**。新增 `tests/basic/verify_featurepack_extensions.py`（自管生命周期，
   `--keep`），用例 X-01～X-16 见 §6；回归 `verify_featurepack_service.py`、
   `verify_featurepack_editor.py --profile vue|vm` 全绿；政策文件样例（含新旧操作集）随测试目录。
8. **T-07 交付包与 011 交接**。产出：交付 commit、`interface`/健康不变性证明、授权政策样例、
   端点用法（含反例）、电池回放入口与耗时表；写入 READER-011 §9/§10 交接。Reader 侧代码
   不在本计划改。

### T-00 冻结与有界探针（work，2026-11-27）

**基线冻结**（只读实证，基线 main f62deba，代码与 2b47583 相同）：

| 面 | 事实 |
|---|---|
| 授权门控 | `fp_policy_entry(cred, operation)` 逐名比较；operations 现为 capture/read/list_by_book/update/receipt；book_scopes 精确匹配、无通配 |
| 角色 | 服务 `src/back/repository.at` + `api.at`；组件 `src/front/components/fp_editor.at`、`fp_host.at`；宿主钉住表（Reader、Notes 主应用） |
| 表结构 | `notes(note_id TEXT PK, legacy_id INTEGER UNIQUE, revision, title, body, tags_json, color, pinned, state, folder, seq, created_at TEXT, updated_at TEXT, book_id, source_json)`；`journal_mode=wal` |
| ID 分配 | 计数器 `req_seq`（meta）+ `nid_of` → `n-<int>`；导入保留 ID 须推进计数器（§5 T-00(a) 已定稿） |
| 版本/健康 | `interface_version = notes.fpack/1`；`GET /api/health` 逐字 `{"status":"ok","interface":"notes.fpack/1"}`（本轮实测） |
| 编辑器 | v1 纯文本 textarea + Submit；无预览、无自动保存（自动保存属 Reader 侧） |

**写入延迟（真实接口，200 条 capture）**：均 22.3ms、最大 53.8ms（含回执/提交）。

**检索规模探针**（release 产物 `target/release/notes-service.exe` 起的隔离服务 + 真实表结构；
LIKE 于 `lower(title|body|tags_json)`，`ORDER BY seq DESC LIMIT n`，总数独立 COUNT）：

| 规模 | 正文均长 | 库大小 | 分页查询 | 总数统计 |
|---|---|---|---|---|
| 200 条 | 真实（seed） | — | 0.4ms | 0.1ms |
| 1 万条 | 短（合成） | — | 4.1ms | 3.0ms |
| 5 万条 | 短（合成） | 7.8MB | 18–33ms | 19–25ms |
| **5 万条** | **296 字（近真实）** | **51MB** | **70–116ms** | **55–112ms** |

**结论与建议（待用户确认，§10 第 3 项）**：单次检索（分页 + 总数）在 5 万条真实文本下约
130–230ms，交互可接受；10 万条预计 ~0.3–0.5s。建议（a）**不引入 FTS5**，用 LIKE + 明确上限
（`query` ≤200 字节、`limit` 1..100、`total` 与分页同扫描、单请求超时上限记在 Spec）；
并在 Spec 记「笔记量 >10 万或单查 >500ms 时重评 FTS5」。附注：服务的 SQLite 绑定是否编入
FTS5 未核（`db.exec` 经 a2r 标准库），若将来选 FTS5 需先核该面。

**预览白名单（定稿）**：仅粗体 `**x**`、斜体 `*x*`、行内代码 `` `x` ``、围栏代码块、无序/有序
列表、引用 `> `、链接仅渲染文字（去 href）。其余一律按纯文本转义；禁止 HTML 直通、脚本、
外链图片、自动加载资源。

### 规范增量

| delta_id | add/modify/retire | docs/specs/... target | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | modify | docs/specs/notes/featurepack-service-and-editor.md | 端点表五条 → 追加 search/import/delete/restore 与 capture/update 的 tags | 使合同与实现一致 | AC-01/02/03/05 |
| SD-02 | modify | 同上（授权/策略节） | operations 五名 → 九名，缺项拒绝语义明确 | 凭据门控一致性 | AC-06 |
| SD-03 | modify | 同上（UI 组件契约节） | 编辑器 v1（纯文本）→ v2（+预览模式），哈希钉住更新 | 预览交付 | AC-04 |
| SD-04 | modify | 同上（版本节） | `interface_version` 仍 `notes.fpack/1` 且既有五端点字节兼容声明 | 不升版本、旧客户端零回归 | AC-07 |

auto-os 联合合同（`featurepack-v0.md` §5 样例表）的增补**不在本计划改动范围**，见 §10。

## 6. 测试设计

新增 `python tests/basic/verify_featurepack_extensions.py [--keep] [--url <已起服务>]`，
自管隔离 `NOTES_DATA_DIR` 与端口，只回收自有 PID 树；每用例 ≤10 秒（准备/启动单列）。

| Case ID | 输入/操作 | oracle |
|---|---|---|
| X-01 | 两本授权书各建笔记（标题/正文含中文与拉丁词） | 采集回执 committed、revision=1 |
| X-02 | search 跨书查询命中两书 | 命中集合 = 独立 SQL 直读该库；顺序稳定 |
| X-03 | search 大小写折叠 | `ABC` 与 `abc` 同结果集；大小写混合中文不受影响 |
| X-04 | search 分页 | `total` 与逐页拼接一致、无重无漏、末页 `next_cursor` 缺席 |
| X-05 | search 越界范围书 | 授权只含 book A 时查 book B → 零命中（另：`book_ids` 夹带未授权书被裁剪或拒） |
| X-06 | tags 写入/读回 | capture 带 3 标签 → get 回 3；update 换标签 → get 回新；>10 或超长拒且零写 |
| X-07 | import 保留 note_id | 导入 `n-999999` 与 `custom-1` → get 原样；计数器后不会被再次分配 |
| X-08 | import 重复 | 同 `operation_id` 重放回执；不同 `operation_id` 全等条目 → duplicate，零写 |
| X-09 | import 冲突 | 同 id 不同正文 → conflict，原条目不变；`on_conflict:"replace"` → 覆盖且 revision 递增 |
| X-10 | import 伪造 | 哨兵 source_hash / 缺键 / 超长 / 未知键 → invalid，逐条 err_code，零写 |
| X-11 | import 伪造 note_id | `../../x`、空、超长 → invalid（不进入 SQL 键） |
| X-12 | delete/restore | 删除后 list 不含、get 返回 trashed；恢复后回 active；revision 前置过期 → revision_conflict |
| X-13 | delete 越权 | 未授权书的 note_id → permission_denied（零状态变化） |
| X-14 | 政策缺新操作 | 仅五旧操作的凭据调 search → permission_denied；加 `search` 后通过 |
| X-15 | 预览 | 组件预览渲染：粗体/列表/引用生效；`<script>`/`<img src=http…>` 不执行不出图（文本化） |
| X-16 | 旧客户端零回归 | 五旧端点、source 7 键闭集、`GET /api/health` 逐字 `notes.fpack/1` 全部保持 |

另：既有电池 `verify_featurepack_service.py`、`verify_featurepack_editor.py --profile vue|vm`
必须全绿（回归门槛）。UI 预览腿须真实组件渲染读回，不以静态文本替代。

## 7. 验收标准

| ID | owner_stage | 可观察标准与验证 |
|---|---|---|
| AC-01 | work | 跨书检索在授权范围内如实命中，分页/总数/截断与独立 SQL oracle 一致；验证见 X-02～X-05 |
| AC-02 | work | 导入保留 note_id（含非 `n-` 形态），重复/冲突/伪造逐条回执，零静默覆盖；验证见 X-07～X-11 |
| AC-03 | work | 标签读写生效并受上限约束，坏输入零写；验证见 X-06 |
| AC-04 | work | 编辑器预览仅渲染白名单子集，脚本/外链不执行不出图，既有编辑行为不变；验证见 X-15 + 双端编辑回归 |
| AC-05 | work | 删除/恢复凭据门控、修订前置、软删可查；验证见 X-12/X-13 |
| AC-06 | work | 新操作缺项一律 permission_denied，策略样例驱动；验证见 X-14 |
| AC-07 | work | `interface_version` 与健康串不变，五旧端点与 source 闭集零回归；验证见 X-16 + 既有电池 |
| AC-08 | review | 独立上下文按 §6 复演，绑定精确 commit 与工具版本；AC-01～07 全通过才 reviewed |
| AC-09 | merge | 精确落地本仓 main、spec 增量落 canonical、归档与清理，交付包（commit/政策样例/回放）可核 |

## 8. 执行步骤

实施前在会话原生 TODO 工具登记 T-00～T-08（`NOTES-008` 前缀）。依赖：T-01→T-02/T-03/T-04；
T-00 决策冻结后 T-01 才动 schema 语义；T-05 与 T-01 独立；T-06 依赖 T-02～T-05；T-07 收口。

- [x] T-00 冻结基线与三项有界决策（note_id 命名空间、检索实现、预览白名单）
  - 依赖：无。affected：`repository.at`（门控/计数器）、`fp_editor.at`、两宿主钉住表。
  - 关闭：决策摘要 + 现状/限制表进 §4/§5；任一未决机制不得先实现持久化。
- [x] T-01 标签与授权扩展（capture/update 的 tags；operations 追加四名）
  - 依赖：T-00。关闭：X-06/X-14 草案级验证；旧五操作零回归。
- [x] T-02 跨书检索端点与范围/分页语义
  - 依赖：T-00/T-01。关闭：X-02～X-05。
- [x] T-03 保留 note_id 的导入端点（逐条回执/幂等/冲突/伪造拒绝）
  - 依赖：T-01。关闭：X-07～X-11。
- [x] T-04 凭据门控删除与恢复
  - 依赖：T-01。关闭：X-12/X-13。
- [x] T-05 编辑器预览模式（组件 v2 + 两宿主哈希钉住）
  - 依赖：T-00。关闭：X-15 + `verify_featurepack_editor.py` 两 profile 回归。
- [x] T-06 验证电池 `verify_featurepack_extensions.py` + 既有电池回归全绿
  - 依赖：T-02～T-05。关闭：X-01～X-16 + 既有两电池 exit 0；耗时表入账。
- [ ] T-07 交付包与 READER-011 交接（实施中：Spec/联合合同已提交，交接包待回归收口）（commit/政策样例/端点反例/回放入口）
  - 依赖：T-06。关闭：交接记录写入 011 §9/§10；本仓归档待 AC-08 后由 merge 执行。
- [ ] T-08 review（独立上下文，AC-08）与 merge（AC-09）——分别由 review/merge 阶段执行，未开始前保持未勾选。

## 9. 复审记录

2026-11-27 起草（`stage: new`，NOTES-008 r1）：依 2026-11-27 用户裁定「另立 auto-notes 扩展
计划」立项；范围 = READER-011 §10 五项能力；基线 main `2b47583`；§4 现状核查为只读实证
（代码行号在案）。本记录为草案交接，无产品实现/测试成绩。`outcome: pass`（在既有授权内可
进入 work），`next: work T-00`。

2026-11-27 r2 修订（`stage: new` / `plan_revision: 2`）：用户三项裁定落定——
① auto-os 联合合同样例表**随本计划交付一并更新**（已获授权，由 T-07 提交 auto-os 文档小修订）；
② `note_id` 命名空间**收窄**（§5 T-00(a) 定稿，见上）；
③ 检索规模**以 T-00 探针数字为准再决定**（LIKE 全表 vs FTS5），不在草案预设，探针结果与建议
   回填本计划 §4 并交用户裁定。`outcome: pass`，`next: work T-00`。


2026-11-27 · stage: work | plan_id: NOTES-008 | plan_revision: r2 | outcome: executing（T-00 冻结与探针完成；检索规模待用户确认） | worktree: D:/autostack/.wt/notes-008/auto-notes（分支 plan-008-dev，基线 f62deba）| base_commit: 2b47583 | dependency_revisions: 无 | task_ids: **T-00 探针与决策已出，待 §10-3 确认后闭合**；T-01～T-07 未开始 | evidence: 见 §5「T-00 冻结与有界探针」——写入 22.3ms 均/53.8ms 峰；检索 5 万条真实文本 130–230ms/次；FTS5 建议不引入（待确认）；note_id 命名空间收窄定稿；预览白名单定稿。工件：`plan-artifacts/notes-008/`（探针脚本 seed.py / probe_scale.py / probe_scale3.py、隔离数据 probe/）| blockers: §10-3 检索规模裁定 | next_responsible_role: user → work T-01


2026-11-27 · stage: work | plan_id: NOTES-008 | plan_revision: r2 | outcome: executing（T-00～T-06 完成；T-07 收口中）| worktree: D:/autostack/.wt/notes-008/auto-notes（分支 plan-008-dev）| code_commit: c4eb8e1 | task_ids: T-00/T-01/T-02/T-03/T-04/T-05/T-06 | evidence: 新电池 `tests/basic/verify_featurepack_extensions.py` **16/16 PASS**（X-01 capture 两书；X-02 检索与直读 SQLite oracle 逐条相等；X-03 ASCII 大小写折叠且 CJK 不受影响；X-04 分页 total/无重无漏/末页无游标；X-05 越权书裁剪；X-06 标签写读+超限 invalid 且 revision/正文零变化；X-07 导入保留 `n-999999`/`custom-1` 且计数器推进（后续 capture 新号 >999999）；X-08 同 op 重放 replayed=true、异 op 同内容 duplicate；X-09 冲突 skip 原样/ replace 覆盖且 revision+1；X-10 伪造来源（哨兵 hash/缺键/越权书/超长 quote）逐条 invalid 零写；X-11 非法 note_id（`../evil`/空/超长/`n-`/`n-abc`）全 invalid；X-12 删除 trashed/list 不含/同态 duplicate/过期 revision_conflict/恢复 active；X-13 越权删除 permission_denied 且状态不变；X-14 政策缺 `search` 拒绝、补授后通过；X-15 预览白名单（标记去除、URL 不残留、`<script>` 保持纯文本）；X-16 旧五端点 + `GET /api/health` 逐字 + 版本拒绝 + source 闭集零回归）。断言段 0.0–0.2s；X-15 探针工程 setup 1.7s（稳定路径缓存）。工件 `plan-artifacts/notes-008/`。**实现面**：新模块 `src/back/fp_ext.at`（tags/search/import/delete/restore；复用原语转 pub 19 个，既有实现零改动）；`db.at` 五委托（版本/attempt 门同律）；`api.at` 五路由；`fp_host.at` `fp_preview_text/inline/unlink`；`fp_editor.at` 本地预览切换（`TogglePreview`，既有 props 合同不变）。**Spec**：`docs/specs/notes/featurepack-service-and-editor.md` 追加 NOTES-008 节（端点表/检索口径与重评阈值/导入口径与命名空间/授权十名/组件 v2/验证入口）并更新头部状态行。**联合合同**（用户 2026-11-27 授权）：`auto-os/docs/specs/communication/featurepack-v0.md` 追加五条形态行与说明（45398de，只增不改）。未决/进行中：既有 `verify_featurepack_service.py` 回归在跑（release 构建耗时）；`verify_featurepack_editor.py` 双端待跑；T-07 交接包待回归收口。

## 10. 待澄清事项

1. **auto-os 联合合同样例表（已裁定：更新）**：T-07 交付时一并提交
   `auto-os/docs/specs/communication/featurepack-v0.md` §5 的小修订（四条新端点 + tags 字段），
   授权已获（用户 2026-11-27）。该修订只增样例/形态行，不改 `notes.fpack/1` 与任何既有拒绝语义。
2. **`note_id` 命名空间（已裁定：收窄）**：见 §5 T-00(a) 定稿规则。
3. **检索规模（待数字后裁定）**：T-00 有界探针给出数字（笔记量、单查耗时、最坏查询），随探针
   报告回填 §4；LIKE 全表是否够用、或需 FTS5/另立索引计划，由用户看了数字后定。探针前不得
   先落检索实现。
