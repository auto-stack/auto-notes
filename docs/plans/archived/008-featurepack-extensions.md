---
plan_id: NOTES-008
status: archived
feature_name: FeaturePack 扩展——跨书检索、保留 note_id 回导、标签、预览、凭据删除
author: [Codex]
created_at: 2026-11-27
updated_at: 2026-11-28
plan_revision: 3
current_step: 9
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

> **r3 有界修订（2026-11-28，work 阶段，复审 F-08）**：把已交付实现的**实际形态**如实写进
> §1/§5/§6/SD 表——标签走独立 `/tags` 端点 + 第十名 `tags`；预览为组件本地 Preview/Edit
> 开关（包版本 0.2.0，无新 prop/回调）；search 条目返回整段 `body`（无 `snippet`/
> `truncated`）；导入的 `revision?` 被忽略；另定稿修复后的边界语义（UTF-8 字节上限、
> `limit`/`book_ids_json` 具名拒绝、LIKE 元字符字面匹配、`note_id` 规范化、导入越权逐条
> `permission_denied`、单事务 + 逐条隔离）。**目标（§1 五项能力）、验收标准 AC-01～09
> 文字、仓库范围均不变**；这是对实现细节的修订，旧文字保留在 Git 历史与 §9。

## 1. 目标

1. **跨书检索**：凭据门控的端点，跨 `book_scopes` 内全部书的标题/正文/标签检索，游标分页、
   真实总数、截断标记；不要求语言学分词（CJK 按连续子串匹配，如实标注）。
2. **保留 note_id 的回导**：调用方指定 `note_id` 导入，服务端校验来源快照与冲突，逐条回执；
   ID 原样保留，重复导入幂等（同 `operation_id` 重放）。
3. **标签读写**：标签可写可读（沿用既有 `tags_json` 列与既有上限），读投影已返回。
   （r3 定稿写入形态：经独立 `POST /api/fp/v1/tags` 端点，capture/update 不携带 tags。）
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
2. **T-01 标签与授权扩展（r3 定稿）**。标签经独立端点 `POST /api/fp/v1/tags`
   `{cred, interface_version, attempt_id, note_id, expected_revision, tags_json, operation_id}`
   写入（数组文本：≤10 项、每项非空且 ≤32 **UTF-8 字节**）；`expected_revision` 前置、
   幂等按 operation_id；capture 固定 `[]`、update 只改正文（二者不携带 tags——r2 原文的
   「capture/update 携带 tags」按实现形态修订，能力不变）。`tags_json` 根节点非 JSON
   数组或元素非法 → `invalid_request` 零写（复审 F-02/F-03）。授权 `operations` 追加
   `tags`/`search`/`import`/`delete`/`restore`（五名 → 十名）；旧凭据条目缺新操作一律
   `permission_denied`，样例政策文件随交付给出。**不新增 source 键、不升版本**。
3. **T-02 跨书检索端点** `POST /api/fp/v1/search`：`{cred, interface_version, query, book_ids?,
   cursor, limit}`；范围 = 授权 `book_scopes` ∩ `book_ids`（缺省全部授权范围）；大小写折叠
   （`lower` 两侧一致比较）；命中返回 `{note_id, book_id, title, snippet, tags, revision}`；
   `total` 与 `next_cursor`；查询 ≤200 **UTF-8 字节**（trim 后非空）、`limit` 1..100
   （0 = 线上缺省 20；<0 或 >100 → `invalid_request`，不钳制）、`cursor` ≥0；
   `book_ids_json` 须为非空字符串的 JSON 数组（否则 `invalid_request`）；查询词按字面
   子串匹配（`%`/`_` 非通配，`ESCAPE '!'`）。条目形态（r3 定稿）=
   `{note_id, revision, title, body, tags, state, seq, book_id}`——返回整段 `body`，
   不返回 `snippet`/`truncated`（正文上限 16KiB，截断在宿主侧）。授权门在查询前。
4. **T-03 保留 note_id 导入端点** `POST /api/fp/v1/import`：`{cred, interface_version,
   operation_id, entries:[{note_id, source_json, text, tags, revision?}]}`；逐条：source 闭集校验
   （含真实 `source_hash`）→ 冲突检测（同 `note_id` 存在且内容不同 = `conflict`；全等 = `duplicate`）
   → 写入保留 `note_id` 与 `revision`；返回逐条 `receipts[]`（`status: committed|duplicate|conflict|
   invalid|permission_denied` + `err_detail`）；同一 `operation_id` 重放原回执。
   **逐条隔离、部分失败如实反馈**（r3 定稿：一笔请求在单个写事务内落库以保证存储原子
   性，但任一条目的校验/授权/ID 冲突只回该条回执，其余条目照常提交——不得整笔
   `storage_*`）；**不静默覆盖**——冲突条目默认跳过，需覆盖时请求带 `on_conflict:"replace"`
   （替换保留原 `created_at`，`revision` 递增）。r3 定稿的边界：`note_id` 的 `n-` 形态
   规范化为无前导零（`n-000500003` ≡ `n-500003`，落库与回执用规范 ID；数值 ≤18 位）；
   条目来源的书**与既有行的书**都必须在 `book_scopes` 内，否则该条 `permission_denied`
   （零写、不出 revision/err_detail）；条目的 `revision?` 被忽略（不参与判定）。
5. **T-04 凭据门控删除/恢复** `POST /api/fp/v1/delete`、`/api/fp/v1/restore`：
   `{cred, interface_version, operation_id, attempt_id, note_id, expected_revision}`；删除 = state
   `trashed`（幂等：已 trashed 返回 `duplicate`），恢复 = state `active`；回执同 update 形态；
   revision 冲突 → `revision_conflict`；书不在 `book_scopes` → `permission_denied`。
6. **T-05 编辑器 Markdown 预览（r3 定稿）**。预览是 `FpNoteEditor` 的**组件本地** UI
   状态：「Preview」/「Edit」按钮切换，预览区渲染 `fp_host.fp_preview_text(draft_text)`；
   **不新增** `mode:"preview"` prop、`on_preview_toggle` 回调、`fp_preview_enabled`（保持
   NOTES-006 冻结的 props/事件合同——既有 create/edit 行为与文案不变）。渲染按 T-00
   白名单输出纯文本节点（不引外部渲染库、不加网络/外链；脚本/外链图片只作文字存在）；
   链接扫描有界且保尾（不静默丢文本）。组件包版本 `0.1.0 → 0.2.0`（内容变更 = 版本
   变更）；本仓的内容 SHA 钉住表（Spec）同步，Reader 侧重钉归其宿主消费计划
   （READER-013，不在本仓改动范围）。
7. **T-06 验证电池与回归**。新增 `tests/basic/verify_featurepack_extensions.py`（自管生命周期，
   `--keep`；被测 exe 绑定本检出，缺失/陈旧给具名准备失败；工件走 `NOTES008_ARTIFACTS` /
   临时目录），用例 X-01～X-24 与编辑器电池 P-1 见 §6；回归 `verify_featurepack_service.py`、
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
| SD-01 | modify | docs/specs/notes/featurepack-service-and-editor.md | 端点表五条 → 追加 search/import/delete/restore/tags（独立标签端点；r3）与各端点边界语义 | 使合同与实现一致 | AC-01/02/03/05 |
| SD-02 | modify | 同上（授权/策略节） | operations 五名 → 十名（含 `tags`；r3），缺项拒绝语义明确 | 凭据门控一致性 | AC-06 |
| SD-03 | modify | 同上（UI 组件契约节） | 编辑器 v0.1.0（纯文本）→ v0.2.0（+本地预览开关，props/事件不变），内容 SHA 钉住更新（r3） | 预览交付 | AC-04 |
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
| X-06 | tags 写入/读回 | `/tags` 写 3 标签 → get 回 3；>10、超长单标签（33 字节）、根节点非数组 → `invalid_request` 且零写（r3） |
| X-07 | import 保留 note_id | 导入 `n-999999` 与 `custom-1` → get 原样；计数器后不会被再次分配 |
| X-08 | import 重复 | 同 `operation_id` 重放回执；不同 `operation_id` 全等条目 → duplicate，零写 |
| X-09 | import 冲突 | 同 id 不同正文 → conflict，原条目不变；`on_conflict:"replace"` → 覆盖且 revision 递增 |
| X-10 | import 伪造 | 哨兵 source_hash / 缺键 / 超长 / 未知键 → invalid，逐条 err_code，零写；来源书越权 → 该条 `permission_denied`（r3） |
| X-11 | import 伪造 note_id | `../../x`、空、超长 → invalid（不进入 SQL 键） |
| X-12 | delete/restore | 删除后 list 不含、get 返回 trashed（断言 revision 同步）；恢复后回 active；revision 前置过期 → revision_conflict |
| X-13 | delete 越权 | 未授权书的 note_id → permission_denied（零状态变化） |
| X-14 | 政策缺新操作 | 仅五旧操作的凭据调 search → permission_denied；加 `search` 后通过 |
| X-15 | 预览（纯函数隔离探针） | `fp_preview_text`：粗体/列表/引用生效；`<script>`/`<img src=http…>` 不执行不出图（文本化） |
| X-17 | import 越权既有行（r3） | 单书凭据对他书笔记 skip/replace → 该条 `permission_denied`、无 revision/err_detail、行零变化；同批合法条目照常 committed |
| X-18 | 坏输入零写（r3） | `tags_json` = `"abc"`/`5`/`{}`/`not json`/`null`/`true` → `invalid_request` 且零写；导入条目同形 → `invalid`；`entries_json` 根非数组 → `invalid_request` |
| X-19 | UTF-8 字节上限（r3） | 标签 30 字节过 / 33 字节拒 / emoji 32 字节过 / 36 字节拒；query 198、200 字节过 / 201 拒；note_id 64 字节过 / 65 拒 |
| X-20 | note_id 规范化（r3） | `n-000777201` 与 `n-777201` 同 ID：落库与回执为规范 ID；同内容 duplicate、异内容 conflict；库内无 `n-0…` 行 |
| X-21 | n- 数值槽占用/溢出（r3） | 外部键占了 legacy 槽后导入该号 `n-<槽>` → 该条 invalid、同批其余 committed；20+ 位数值 → invalid；不整笔 `storage_unwritable` |
| X-22 | LIKE 元字符字面匹配（r3） | `%`/`_`/`P_`/`!%`/`!!` 等命中数 = 独立 SQL `instr` oracle（`%` 不再命中全部） |
| X-23 | search 越界具名拒绝（r3） | `limit` -1/101/1000 → `invalid_request`，0 = 缺省；`book_ids_json` 非数组/非字符串元素/空串 → `invalid_request` |
| X-24 | 预览保尾（r3） | `"x["*70 + "TAIL 尾巴"`、70 链接、5000 链接后的结尾句全部保留；63 记号为对照 |
| P-1 | 预览真实组件（编辑器电池 vue 轨，r3） | 点 Preview → DOM 读回纯文本（标记去除、列表/引用文本形态、`<script>`/外链图片仅为文字）；无 script/img/a 节点、无 src/href/on* 属性、零外部请求；点 Edit 回编辑且草稿逐字不变 |
| X-16 | 旧客户端零回归 | 五旧端点、source 7 键闭集、`GET /api/health` 逐字 `notes.fpack/1` 全部保持 |

另：既有电池 `verify_featurepack_service.py`、`verify_featurepack_editor.py --profile vue|vm`
必须全绿（回归门槛）。UI 预览腿须真实组件渲染读回，不以静态文本替代（P-1，编辑器电池
vue 轨；X-15/X-24 是纯函数探针，只作补充）。vm 轨按 §10-6 裁定以「相对基线零回归」关闭。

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
- [x] T-01 标签与授权扩展（独立 `/tags` 端点 + 第十名 `tags`；r3 定稿）
  - 依赖：T-00。关闭：X-06/X-14/X-18/X-19 绿；旧五操作零回归（服务电池 67/0/0）。
  - 修复轮（2026-11-28）：F-02 根节点非数组零写、F-03 UTF-8 字节上限——7f890d0。
- [x] T-02 跨书检索端点与范围/分页语义（r3：字面匹配 + 具名拒绝）
  - 依赖：T-00/T-01。关闭：X-02～X-05、X-22、X-23 绿。
  - 修复轮（2026-11-28）：F-05 LIKE 转义 / limit·cursor·book_ids 拒绝、F-03 query 字节上限——7f890d0。
- [x] T-03 保留 note_id 的导入端点（逐条回执/幂等/冲突/伪造拒绝/越权拒绝；r3）
  - 依赖：T-01。关闭：X-07～X-11、X-17、X-20、X-21 绿。
  - 修复轮（2026-11-28）：F-01 既有行 scope 门、F-04 note_id 规范化与槽占用逐条回执——7f890d0。
- [x] T-04 凭据门控删除与恢复
  - 依赖：T-01。关闭：X-12/X-13。
- [x] T-05 编辑器预览（组件本地 Preview/Edit 开关；包版本 0.2.0 + Spec 内容 SHA 重钉；r3 定稿）
  - 依赖：T-00。关闭：X-15/X-24 + 编辑器电池 P-1（真实组件 DOM 读回）+ 两 profile 回归
    （vm 按 §10-6「相对基线零回归」）。
  - 修复轮（2026-11-28）：F-07 预览保尾、F-06 真实组件用例 P-1；vue **33/0/0 exit 0**
    （29 既有 + P-1a～d），vm **11 PASS/7 FAIL 且失败集与基线逐条相同**——7f890d0。
- [x] T-06 验证电池 `verify_featurepack_extensions.py` + 既有电池回归全绿（X-01～X-24；r3）
  - 依赖：T-02～T-05。关闭：X-01～X-24 全绿 + 既有电池（vm 按 §10-6 口径）；耗时表见 §9。
  - 修复轮（2026-11-28）：F-09 入口绑定被测树（缺失/陈旧=具名准备失败，不再按 mtime
    选别处 exe、不再回退 `auto service --server rust`、不硬编码 plan-artifacts）、F-11 断言
    补齐；新基线：扩展 **25/25 exit 0**、服务 **67/0/0 exit 0**、编辑器 vue **33/0/0 exit 0**、
    vm 零回归——7f890d0。
- [x] T-07 交付包与 READER-011 交接（commit/政策样例/端点反例/回放入口）
  - 依赖：T-06。关闭：交接记录写入 011 §9/§10；本仓归档待 AC-08 后由 merge 执行。
- [x] T-08 review（独立上下文，AC-08）与 merge（AC-09）——分别由 review/merge 阶段执行，未开始前保持未勾选。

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

2026-11-27 · stage: work | plan_id: NOTES-008 | plan_revision: r2 | outcome: blocked（代码/API 面完成；T-05/T-06 因前端编辑器电池环境阻塞未闭合；交付包与交接已就绪） | worktree: D:/autostack/.wt/notes-008/auto-notes（分支 plan-008-dev；已 rebase 到 main，main 侧 349af1d 含 T-00～T-06 记录）| base_commit: 2b47583 | code_commit: c4eb8e1（实现+扩展电池）→ 984abe4（Spec 增补）→ 0b6b940（pac.at 路径修） | task_ids: T-00～T-04 完成；T-05 实现完成、回归环境阻塞；T-06 扩展/服务电池绿、编辑器电池环境阻塞；T-07 交付包完成；T-08 未开始 | evidence: **新增实跑（本轮）**：① `verify_featurepack_service.py` PASS=67 FAIL=0 SKIP=0 exit 0（release 服务；`plan-artifacts/notes-008/reg-service.log`）；② `verify_featurepack_extensions.py` 16/16 PASS（X-01～X-16，断言段 0.0–0.2s，`ext-run-20261127-160627/`）；③ `auto ui inspect src/front/components/fp_editor.at` exit 0，SFC 6062 bytes 且 Preview/TogglePreview/preview_text 在场（`fp_editor_sfc_inspect.log`；生成面证据，不是运行面）。**编辑器电池（`verify_featurepack_editor.py --profile vue`）两次实跑均未通过，原因已定位为环境**：首跑 `ERR_PNPM_LINKED_PKG_DIR_NOT_FOUND`——`pac.at` 的 `file:` 依赖按项目根相对求值（`vue.rs project_npm_file_path` 以 `root.join(path)` 落 package.json），原 `../../../vendor/...` 被拼成仓库根之外；已修为 `vendor/auto-down/autodown/packages/engine`（0b6b940）并把 worktree `vendor/auto-down` 补齐。修后复跑仍失败于 npm 源：`repo.huaweicloud.com` 全部请求 `UND_ERR_DESTROYED`（2 retries 后 `pnpm exited 1`）；`npm_config_offline=true` 无效（无 lockfile 时 pnpm 仍做 registry 解析，第三次实跑 `reg-editor-vue3.log`）。即：**非代码失败，本机当前无 npm 源**。unblock：在有 npm 源（或预置 `gen/front/vue/node_modules` + lockfile）的环境跑同一命令；工件目录 `plan-artifacts/notes-008/`。**交付包（T-07）**：交付 commit = c4eb8e1（实现+测试）/ 984abe4（Spec）/ 0b6b940（构建路径修）/ 45398de（auto-os 联合合同，只增不改）；`interface_version` 与 `GET /api/health` 逐字 `notes.fpack/1`（X-16 + 服务电池）；授权政策样例 `ext-run-20261127-160627/fp-policy.json`——三 cred：十名全授（fp-ext-full）、旧五名+search（fp-ext-old，X-14 反例）、单书 scope（fp-ext-s1，X-05/X-13 越权反例）；操作集合 = capture/read/list_by_book/update/receipt/tags/search/import/delete/restore。**端点用法与反例**（详表见 Spec NOTES-008 节）：tags 超限/非法 → `invalid_request` 零写；search 空/超 200 字节 → `invalid_request`、越权书被裁剪、limit 1..100；import 逐条回执（`invalid/duplicate/conflict/committed`）+ 同 `operation_id` 重放 `replayed=true`、`on_conflict=skip|replace`、伪造来源/note_id 整笔零写；delete/restore revision 前置（`revision_conflict`）、越权 `permission_denied`、同态 `duplicate`。**耗时**：capture 均 22.3ms/峰 53.8ms（200 次）；跨书检索 5 万条真实文本 130–230ms/次（T-00 探针，不引入 FTS5，>10 万或 >500ms 重评）；扩展电池断言段 0.0–0.2s；X-15 探针 setup 1.7s | blockers: T-05/T-06 的编辑器电池环境阻塞（§10-4）；T-08 review 需在可跑该电池的环境复演 | next_responsible_role: user（安排可跑前端电池的环境或裁定接受边界）→ review T-08

2026-11-27 晚 · stage: work | plan_id: NOTES-008 | plan_revision: r2 | outcome: executing（环境阻塞大部分解除；vue 轨编辑器电池绿，vm 轨待复跑定性） | worktree: D:/autostack/.wt/notes-008/auto-notes（plan-008-dev @ b8c9ebe；代码未变）| code_commit: c4eb8e1→984abe4→0b6b940（同前）| task_ids: T-05/T-06 仍未闭合（仅差编辑器电池 vm profile）| evidence: **`verify_featurepack_editor.py --profile vue` PASS=29 FAIL=0 SKIP=0 exit 0**（`plan-artifacts/notes-008/reg-editor-vue8.log`；探针 29 项含 S-3a0～S-3c4 检查点/丢回包恢复、E-5a～E-5d 冲突保输入与 Rebase、E-7a～E-7d 存储故障错误态）。**此前「npm 源不可达」的诊断更正**：镜像本身可达（curl/node fetch 200）；真因三层——① pnpm 默认网络并发下大量并发 GET 报 `UND_ERR_DESTROYED`，`--network-concurrency 2` / `npm_config_network_concurrency=2` 即通过；② `gen/front/vue/package.json` 是生成物，`pac.at` 修正后工具不会因 `file:` 路径变化重写它，旧路径残留——需删/改生成物让安装拿到正确路径；③ worktree 缺 `tests/node_modules`（playwright）与对应 chromium 构建（1255）。三者均为环境预置，不涉仓库代码。**vm profile（`--profile vm`）**：9 PASS 后 `vm-M-5b0-error-state-on-storage-fault`（observed=dirty，want error）与 `vm-M-5a-checkpoint-persisted`（found=False）FAIL，随后整跑挂到 1500s 超时（`reg-editor-vm1.log`）。当次机器上有他会话 7 个 cargo/rustc 并发（21:06 起）——原生窗口高负载丢事件是 auto-ui DEBT-008 在案模式；两条均属 create 链（裁定②范围内），不能记 BOUNDARY。**未定性**：是负载致假失败还是 vm 轨既有红（历史上 vm 只记过 4/0/1，无全绿基线）。**下一步**：机器空闲后原命令复跑；若仍红，在基线 `2b47583` 同命令对照，定性为既有红则如实记为基线环境红（不计本计划回归），否则修复 | blockers: 机器空闲窗口（他会话构建占用） | next_responsible_role: work（复跑 vm → 定性 → 勾 T-05/T-06）

2026-11-27 夜 · stage: work | plan_id: NOTES-008 | plan_revision: r2 | outcome: **waiting**（vm 轨已定性：基线既有红、本计划零回归；T-05/T-06 关闭口径需用户裁定） | code_commit: 不变（b8c9ebe；本轮只跑测试）| evidence: **机器空闲后复跑** `verify_featurepack_editor.py --profile vm`：整跑完成（不再超时），PASS=11 FAIL=7；**基线对照**——在主检出（`src`/`tests` 相对 `2b47583` 零差异，即基线代码）跑同一命令：PASS=11 FAIL=7，**失败集逐条相同**（vm-M-5b0-error-state-on-storage-fault、vm-M-5a-checkpoint-persisted、vm-M-6a-create-slot-survives-restart、vm-M-6c-create-state-restored-pending、vm-M-6d-create-text-restored、vm-M-2a-recovered-create-saved、vm-M-2b-recovered-server-body）。结论：vm 轨这 7 条是**基线既有红**（create 链检查点/存储故障/重启恢复，走 AutoUI MCP 原生输入），NOTES-008 未引入回归；vue 轨 29/0/0。**证伪一条假设**：曾怀疑 NOTES-008 把 textarea 包进 `if .show_preview {} else {}` 条件子树触发 VM「条件子树回调不注册」缺口——基线无此改动却同样失败，假设不成立。日志：`plan-artifacts/notes-008/reg-editor-vm2.log`、`reg-editor-vm-baseline.log`。**关闭口径**：T-05「两 profile 回归」与 T-06「既有两电池 exit 0」按字面要求 vm exit 0，而 vm 在基线即红——本计划不修基线红（不扩大范围），故两项仍未勾选 | blockers: §10-6（vm 基线红的关闭口径） | next_responsible_role: user

2026-11-28 · stage: work | plan_id: NOTES-008 | plan_revision: r2 | outcome: **pass**（execution_done；用户裁定 §10-6 采纳 (a)） | worktree_path: D:/autostack/.wt/notes-008/auto-notes | branch: plan-008-dev | base_commit: 2b47583 | code_commit: c4eb8e1→984abe4→0b6b940 | dependency_revisions: 无 | task_ids: T-00～T-07 完成（T-08 review/merge 归后续阶段，不计） | evidence: 用户裁定（2026-11-28，「按照建议做」）：T-05/T-06 以「相对基线零回归」关闭——扩展电池 X-01～X-16 **16/16**；服务电池 **67 PASS / 0 FAIL exit 0**；编辑器电池 **vue 29/0/0 exit 0**；编辑器电池 vm 在基线与本分支上同为 **11 PASS / 7 FAIL 且失败集逐条相同**（零回归），7 条基线红（create 链检查点/存储故障/重启恢复）**另立计划处理，不在本计划范围**。T-07 交付包（交付 commit、政策样例、端点反例、回放入口与耗时）已写入 §9，交接已落 READER-011 §9/§10。只读依赖：auto-os 联合合同 45398de（只增不改） | blockers: 无 | next_responsible_role: review（T-08，独立上下文）

2026-11-28 · stage: goal | plan_id: NOTES-008 | plan_revision: r2 | round: 1 | from: work | to: review | status: execution_done | outcome: pass（用户授权：派独立子代理复审） | worktree: D:/autostack/.wt/notes-008/auto-notes | commit: 7289195（code c4eb8e1/984abe4/0b6b940） | next: review

2026-11-28 · stage: review | review_scope: final | reviewer_identity/limitations: 独立子代理（新上下文，未参与实现；模型会话 ID 未暴露；全部裁定取自本会话亲跑与亲读，不采信 work 自述）| plan_id: NOTES-008 | plan_revision: r2 | outcome: **needs_fix** | worktree_path: D:/autostack/.wt/notes-008/auto-notes | branch: plan-008-dev | reviewed_commit: a4035847c6cd6d52425b5ed919de02762efa1b3f（代码 = b2bc109→984abe4→0b6b940；其上仅计划文档提交）| base_commit: 2b4758337de4cdb0b7909987813f58ce5111789b | dependency_revisions: 无代码依赖；只读依赖 auto-os `docs/specs/communication/featurepack-v0.md` @ 45398de83fde3c386d7171c2f3dc5782adfbbfd7（auto-os HEAD 祖先，工作树该文件无改动）| spec_inputs: `docs/specs/notes/featurepack-service-and-editor.md` @ HEAD sha256 a65ad5b7…24ad8；`git diff 2b47583..HEAD -- docs/specs` sha256 58594656…a95fa | 工具: Python 3.14.2 · node v25.2.1 · auto 0.1.0+plan-890-verified-r7-t19-116-gc879b3e | 工作树: `git status` 干净，无未提交实现改动 | 基线更正: 派单所称 code_commit `c4eb8e1` 不是 HEAD 祖先（rebase 前对象；与 b2bc109 的 `src tests` diff 为空）；主检出计划副本 @ 349af1d 落后工作树副本（缺 a4285df/b513f81/7289195/a403584 的记录，`status: drafting`/`current_step: 7`），与派单「两处内容应一致」不符——本回执按派单写主检出副本，两份文本的合并归计划所有者。

**机器占用**: 开跑时他会话正在跑 `cargo test -p auto-ui-runtime --features ace-bridge --test plan105_u03_sites / plan114_widget_packages / plan1135_gallery_store`（PID 30860/34448 等），随后转为 `D:\autostack\.wt\lang-1142\auto-lang` 的 `cargo test -p auto-lang-core … gen1_cl_matrix_replay` + rustc；两轮有界等待（47s、320s）内未出现 ≥40s 空闲窗（`plan-artifacts/notes-008/review/wait.log`、`wait2.log`、`busy-at-end.log`）。00:39:06 等到瞬时 0 进程后做了一次 `cargo build -p auto-notes-55296b86-back`（dev；复查时已有 2 个进程在跑，仍执行了——0.73s `Finished` 无编译，只短暂持锁；如实记录）。

**本会话实跑**（工件 `D:/autostack/plan-artifacts/notes-008/review/`）:

| 命令 / 范围 | 结果 | 准备 | 发现 | 测试 | 清理 | 总墙钟 |
|---|---|---|---|---|---|---|
| `python tests/basic/verify_featurepack_extensions.py --service-exe <工作树 debug exe>`（工作树内；`NOTES008_ARTIFACTS=…/review`）| PASS=16 FAIL=0 exit 0 | 服务启动（含在总时长）| — | 见下表 | taskkill 自有 PID | 6s |
| 同命令**不带** `--service-exe`（即 §6 文档命令）| PASS=1 FAIL=10 后异常退出 exit 1 | — | — | — | — | ≈6s |
| `review/probe.py <debug exe>`（复审人反例 P1–P9）| 两次运行结果一致，exit 0 | — | — | — | — | 每次数秒 |
| `review/preview_probe.py 17895 / 17896`（预览纯函数，VM 轨，HEAD 源抽取）| 15 + 6 例，无崩溃 | 0.6s / 0.5s | — | — | — | — |
| `cargo build -p auto-notes-55296b86-back`（rust-workspace）| exit 0 `Finished dev` 0.73s，exe 未变（2026-11-27 22:39:18，sha256 7e6529a4…5684）| — | — | — | — | 1s |

被测二进制: `generated-consumers/f3f98a9e/debug/auto-notes-55296b86-back.exe`（工作树生成成员；生成 Rust 含 HEAD 的字面量与 `chars().count() > 32` 等当前实现特征；cargo 判定生成成员新鲜）。**未跑（如实）**: `verify_featurepack_service.py`（自管生命周期走 `auto service --server rust` = cargo release，机器全程被他会话占用）、`verify_featurepack_editor.py --profile vue`（pnpm + 构建，约 25 分钟，同因；且代码已知需修，不把全局回归花在待修代码上）、`--profile vm`（12 分钟且对负载敏感）。**复用的既有证据**（非本会话运行）: 服务电池 67/0/0（`reg-service.log`，release exe 16:21 晚于代码提交 16:11）、vue 29/0/0（`reg-editor-vue8.log`）、vm 两轨日志。

**新增用例耗时**（本会话实测，机器有负载，偏保守）: X-01 0.08s · X-02 0.01 · X-03 0.05 · X-04 0.03 · X-05 0.03 · X-06 0.03 · X-07 0.04 · X-08 0.04 · X-09 0.04 · X-10 0.02 · X-11 0.09 · X-12 0.08 · X-13 0.01 · X-14 0.01 · X-15 2.1s（探针启动 2.1 + 断言 0.00，合计含 setup）· X-16 0.08。全部 ≤10s，无超线用例。X-15 走 `auto service --server vm`（日志为 VM HTTP service，未触发 cargo）。每日测试不内建：扩展电池本体只执行既有 exe，合规；但选 exe 的方式不绑定（见 F-09）。

**vm 基线对照可信度**: `diff reg-editor-vm2.log reg-editor-vm-baseline.log` 逐字节相同（PASS 11 / FAIL 7 / BOUNDARY 10，失败集七条逐条一致）；主检出 `git diff --stat 2b47583 HEAD -- src tests` 为空且工作树干净，支持「基线跑在基线代码上」。局限：两份日志逐字节相同而复审人未重跑，运行来源无法独立证实；用户已授权按「零回归」关闭，故不因 vm 基线红判 needs_fix。

**acceptance_results**（AC → 证据 → 裁定）:
- AC-01 → X-02～X-05 复演通过；反例 P5（F-03/F-05）→ **partial**
- AC-02 → X-07～X-11 复演通过；反例 P1（F-01 跨书越权覆盖）、P3（F-04 整笔回滚）→ **fail**
- AC-03 → X-06 通过；反例 P4（F-02 坏输入清空标签、F-03 字节上限）→ **fail**
- AC-04 → X-15 通过但非真实组件渲染（F-06）；预览丢尾（F-07）；vue 29/0/0 为复用证据且无预览用例 → **partial**
- AC-05 → X-12/X-13 通过；P6/P8 复核门控、修订前置、`get` 返回 trashed 均符合 → **pass**（附检查性观察 F-10）
- AC-06 → X-14 + P8（五新端点 × 旧五名/未知/空凭据/错版本）全部 `permission_denied`/`unsupported_version` → **pass**
- AC-07 → X-16 通过；服务电池 67/0/0、vue 29/0/0、vm 零回归为**复用**证据（本会话未重跑）→ **pass（证据复用）**
- AC-08 → 不授予。AC-09 → 归 merge，未评估。

**findings**（发现 → 不变量 → 受影响路径 → 建议；复现输入均在 `review/probe.py` / `review/preview_probe.py`，原始输出 `probe2.log`、`preview-probe2.out`、`preview-probe3.out`、`ext-default-exe.log`）:
- **F-01（高，AC-02，T-03）import `replace` 跨书越权写 + 回执泄露。** 发现: 仅授权 `book:B` 的凭据对 `book:A` 的笔记提交 `{note_id:<A 的笔记>, source_json:{book_id:"book:B"}, text:"越权改写"}`、`on_conflict:"replace"` → `committed` rev 2，`book:A` 行正文/标签/source 被改写；`skip` 模式返回 `conflict` 并带出该笔记当前 revision。不变量: `book_scopes` 是唯一授权边界（计划 §5 T-04、auto-os 45398de「越权在业务前拒绝」）。路径: `fp_ext.at fp_import` 既有行分支（`erows` 查询后只比内容，未对既有行的 `book_id` 做 `fp_scope_allows`）。建议: 既有行的书也必须过 scope 门（逐条 `invalid`/拒绝），并补一条反例用例。
- **F-02（高，AC-03，T-01）坏输入非零写。** 发现: `POST /api/fp/v1/tags` 传 `tags_json` = `"abc"`、`5`、`{}`、`not json` → `ok:true`、标签被置 `[]`、revision+1；import 条目同形被当「无标签」`committed`。不变量: AC-03「坏输入零写」。原因（已证实于生成代码与实测）: `json.parse` 失败不抛异常，`json.len` 对非数组得 0 → 规范化为 `[]`；`catch` 与「must be a JSON array」拒绝分支不可达。建议: 规范化前判定根节点是否为数组，否则 `invalid_request`。
- **F-03（中，AC-01/AC-03）字节上限实为字符数。** 发现: 33–99 字节的 CJK 标签通过（100 字符才拒）；67 个 CJK 字（201 字节）的 query 通过。不变量: Spec/计划/auto-os「每项 ≤32 字节」「query ≤200 字节」。原因（已证实）: 生成 Rust 为 `s.chars().count() > 32`。
- **F-04（中，AC-02，T-03）`n-` 前导零导致整笔回滚。** 发现: 已存在 `n-500003` 时导入 `n-000500003` → 整个请求 `{"ok":false,"err_code":"storage_unwritable"}`，同批其它合法条目一并丢失（`n-600001` 实测未落库）。不变量: Spec「任一条目校验失败只影响该条，其余照常提交」。原因: `n-000…` 过了 ID 校验但 `legacy_id`/`seq` 取相同数值，撞 `legacy_id UNIQUE`。附带: `n-99999999999999999999` 被接受但落为计数器号（500009），「计数器推进到不小于其数值」对溢出值不成立。
- **F-05（中，AC-01，T-02）检索边界语义与计划不符。** 发现: query=`%` 或 `_` → `total`=全部（LIKE 元字符未转义，`P_` 命中 3 条无该字面量的笔记）；`limit`=0/-1/101/1000 被静默钳制而非按计划「1..100」拒绝；`book_ids_json`=`5`/`{}`/`not json`/`null` → `ok:true total:0`，拒绝分支不可达。
- **F-06（中，AC-04，T-05/T-06）预览无真实渲染证据。** 发现: X-15 是把 `fp_host.at` 三个函数按源码文本抽到独立探针工程里经 VM 跑，不是组件渲染读回；编辑器电池 29 条不含预览用例（日志仅在横幅 dump 里出现 "Preview" 字样）。不变量: §6「UI 预览腿须真实组件渲染读回，不以静态文本替代」。建议: 在 vue 轨加一条真实点击 Preview 后读回文本的用例（含 CJK、链接、`<script>`）。
- **F-07（中低，AC-04，T-05）预览静默丢尾。** 发现: 单行 70 个未闭合 `[`（`"x["*70 + "TAIL 尾巴"`）或 70 个链接 → 64 个记号之后的全部文本消失；63 个时完整。不变量: Spec v2「其余一律按纯文本」。原因: `fp_preview_unlink` 的 `guard<64` 循环退出时未把剩余 `rest` 接回输出。
- **F-08（中，计划一致性）实现与已批准计划有多处偏差，且未入计划修订、无用户裁定记录。** (a) 标签: 计划 §1-3/T-01/X-06 = capture/update 可携带 tags、operations 九名（SD-02「五名→九名」）；实现与 Spec/auto-os = 独立 `/api/fp/v1/tags` 端点 + 第十名 `tags`。(b) T-05 = `mode:"preview"` 属性、`on_preview_toggle`、`fp_preview_enabled`、组件版本 +1、两宿主钉住表同步；实现 = 组件本地 `TogglePreview`，`src/front/components/package.at` 版本仍 `0.1.0`，diff 内无任何钉住表改动。(c) search 条目: 计划 `{note_id, book_id, title, snippet, tags, revision}` + 截断标记；实现返回整段 `body`、`seq`、`state`，无 `snippet`/`truncated`。(d) entries 的 `revision?` 被忽略。建议: 由 work 走计划修订（plan_revision +1）把上述定稿，或按计划实现。
- **F-09（中，T-06/AC-07 可复现性）永久验证入口不绑定被测树、不耐久。** 发现: 在工作树内按 §6 原样运行 `python tests/basic/verify_featurepack_extensions.py` → PASS=1 FAIL=10 后异常退出；`find_prepared_exe` 按 mtime 取任意 `auto-notes-*-back.exe`，本机解析到主检出的 `auto-notes-30db9907-back.exe`（基线构建）而非工作树的 `55296b86`。另: 脚本默认把运行目录与探针工程写到 `D:/autostack/plan-artifacts/notes-008/`（merge 收口会删除该 scope）并硬编码五个 `AUTO_*_ROOT` 绝对路径。work 记录的 16/16 未注明所用 exe。建议: 按工作树解析/要求显式 `--service-exe`，缺失时给出具名准备失败；探针落临时目录。
- **F-10（低，检查性，未复现并发）** `fe_state_change` 在 `BEGIN IMMEDIATE` 之前读取 `state/revision` 并在事务内沿用（既有 `fp_update` 的 revision 读取在事务内）→ 并发下修订前置可能对着过期值；同态 `duplicate` 判定先于 revision 比较（错 `expected_revision` 也返回 ok）。建议: 读取移入事务；同态是否校验 revision 请在 Spec 明确。
- **F-11（低，测试断言缺口）** X-12 未断言「get 返回 trashed」（复审实测符合）；X-06 无超长单标签与非数组用例；X-05 无「`book_ids` 全为越权书」以外的拒绝面。
- **非阻断观察**: 同 `operation_id` 异载荷（import/tags/delete↔restore 共用 op 名）均 `request_conflict` 且零写（P2）；`n-0`、`N-7`、`.`、`-` 被当作外部键接受（符合「非 n- 形态」规则字面）；缺 `principal` 的政策条目可读不可写；缺 `operations` 条目被拒；201 条 entries 被拒；缺 `attempt_id`/`on_conflict` 走 HTTP 422（框架层）。

**pending_closeout_gates**: 修复后在新冻结基线上重跑受影响门——扩展电池（带显式 exe）+ 新增反例用例、服务电池、编辑器电池 vue 轨（本会话均未重跑后两者）；vm 轨维持「相对基线零回归」口径（已授权）。| affected task_ids: T-01、T-02、T-03、T-05、T-06（按派单要求未改勾选，交 work 重开）| next: work（按 F-01～F-09 修复并提交；F-08 需计划修订）→ review 复审受影响 AC

2026-11-28 · stage: goal | plan_id: NOTES-008 | plan_revision: r2 | round: 2 | from: review | to: work | status: executing | outcome: needs_fix（独立复审 ccd554d；状态修复 execution_done→executing；受影响 T-01/T-02/T-03/T-05/T-06 重开） | worktree: D:/autostack/.wt/notes-008/auto-notes | commit: a403584 | next: work

2026-11-28 · stage: new（work 内的有界修订）| plan_id: NOTES-008 | plan_revision: **3** | from: work（复审 F-08 / needs_fix）| outcome: **pass**（r3 定稿，next: work 继续修复轮）| 变更面: §0 修订说明、§1-3 括注、§5 T-01/T-02/T-03/T-05/T-06、SD-01/02/03、§6 用例表（X-06/10/12/15 修订 + X-17～X-24、P-1 新增）| **不变**: §1 五项目标、§7 AC-01～09 文字（已逐字核对未改）、仓库范围 | 修订内容: ① 标签 = 独立 `/api/fp/v1/tags` + 第十名 `tags`（capture/update 不携带）；② 预览 = 组件本地 Preview/Edit 开关、无新 prop/回调、`fp_preview_enabled` 不设，包版本 0.2.0 + Spec SHA 重钉（Reader 侧重钉归 READER-013）；③ search 条目 = 整段 `body`，无 `snippet`/`truncated`；④ 导入 `revision?` 被忽略；⑤ 修复后边界语义（UTF-8 字节上限、`limit` 0=缺省且越界拒绝、`book_ids_json` 须为非空字符串数组、LIKE 字面匹配、`note_id` 规范化、越权逐条 `permission_denied`、单事务 + 逐条隔离）| 依据: auto-plan-new「Revisions and authorization」——实现细节修订、目标与 AC 不变，沿用既有授权 | next: work（修复轮收口）

2026-11-28 · stage: work | plan_id: NOTES-008 | plan_revision: r3 | outcome: **pass**（execution_done）| worktree_path: D:/autostack/.wt/notes-008/auto-notes | branch: plan-008-dev | base_commit: 2b47583 | code_commit: 7f890d0（实现 + 永久用例）→ 8277e17（Spec r3 同步）| dependency_revisions: 无代码依赖（auto-os 联合合同 45398de 只读；本轮未改他仓）| task_ids: T-01/T-02/T-03/T-05/T-06 重开项全部闭合；T-00/T-04/T-07 维持；T-08 归 review/merge | blockers: 无 | next_responsible_role: review（T-08，独立上下文复审受影响 AC-01～04、06、07 与 r3 修订）

**入口核对**: `git rev-parse --show-toplevel` = 工作树、分支 `plan-008-dev`、起点 HEAD 9a56fc5（= 复审 reviewed_commit a403584 之上的纯计划文档提交，`src`/`tests` 零差异）、工作树干净。**工具**: Python 3.14.2 · auto CLI（同复审）· cargo dev profile。

**闭环行（发现 → 不变量 → 受影响路径 → 修复与永久用例 → 当前结果 → 剩余缺口）**。工件根 `D:/autostack/plan-artifacts/notes-008/fix/`；「红」= 修复前 exe（HEAD 9a56fc5 的 debug 构建，运行时以 `--service-exe` 显式指定该 exe 的副本 `old-back-9a56fc5.exe`，sha256 7e6529a4…5684，与复审被测二进制相同；副本 32MB 已在收口时删除，构建产物仍在 `generated-consumers/f3f98a9e/debug/` 但已是修复后版本）跑**同一份新电池**的输出，`ext-red-before-fix-3.log`（exit 1，PASS=13 FAIL=12）；「绿」= 修复后 `ext-green-final.log`（exit 0，PASS=25 FAIL=0）。复审反例回放 `probe-after-fix.log`（`review/probe.py` 原样对新 exe）。

- **F-01** → `book_scopes` 是唯一授权边界，条目来源书与**既有行的书**都须过门 → `fp_import` 既有行分支（skip / replace / 同内容 duplicate）+ 同因面「条目来源书越权」 → 既有行 `book_id` 过 `fp_scope_allows`，越权逐条 `permission_denied`（无 revision、无 err_detail）；来源书越权由 `invalid` 改为同码；**X-17**（skip/replace/同批混合，行零变化、合法条目照常 committed）、X-10 期望更新 → 红: X-17 FAIL（skip 回 `conflict` 并带出 revision 3；replace 回 `committed`、行被改写）→ 绿: X-17 PASS；probe P1a/P1b = `permission_denied`、P1c 行不变 → 剩余: 无（请求级整笔拒绝不提供，与计划「逐条回执」一致）。
- **F-02** → 坏输入零写 → `/tags` 的 `tags_json`、import 条目 `tags_json`；同因面 `entries_json`、`book_ids_json` 根节点 → `fe_json_array` 显式核根节点（`json.parse` 失败不抛得 null、`json.len` 对非数组得 0，原 catch/拒绝分支不可达）→ **X-18**、X-06 补非数组用例、X-23b → 红: X-06/X-18 FAIL（`"abc"`/`5`/`{}`/`not json` → `ok:true`、标签置 `[]`、revision+1）→ 绿 → 剩余: 行为收紧一处——导入条目**缺** `tags_json` 由「当无标签」改为 `invalid`（已入 Spec）。
- **F-03** → 凡声明为字节的上限按 UTF-8 字节 → 标签 32、`query` 200、`note_id` 64（a2r 对局部字符串 `len()` 生成 `chars().count()`）→ `fe_utf8_len` 统一判定 → **X-19**（30/33 字节、emoji 32/36 字节、query 198/200/201、note_id 64/65）→ 红: 33 字节标签通过、revision 多推进 → 绿 → 同类核查: `text` 1..=16384 已是字节；**来源 7 键字段**（book_id/source_hash 128、title/author/quote 256、locator 64/1024）实为**字符数**，属 NOTES-006 冻结面且 Spec 未声明字节——未改，已在 Spec NOTES-008 节明示单位 → 剩余缺口: 若要把来源字段改字节属 NOTES-006 合同变更，不在本计划。
- **F-04** → ID 冲突只影响该条；`n-` 数值同值即同 ID → 既有行查找/落库/回执；同因面 legacy 槽被外部键占用、溢出数值 → `fe_note_id_canon` 去前导零（落库与回执用规范 ID）、数值 >18 位 `invalid`、legacy 槽占用预检逐条 `invalid` → **X-20**、**X-21** → 红: X-20 FAIL（`n-000777201` 另立一行）、X-21 FAIL（整笔 `storage_unwritable`、溢出 ID 被接受落为计数器号）→ 绿；probe P3 `n-000500003` → `conflict`（不再 storage 错误）、P3 batch 两条逐条回执 → **计划/Spec 原文对照**: 计划 §5 T-03「逐条提交、部分失败如实反馈」、Spec「单事务……任一条目校验失败只影响该条，其余照常提交」——二者一致，故**保留单事务**（存储原子性）+ 逐条隔离，只修 ID 规范化与回执 → 剩余: 无 SAVEPOINT；预检覆盖 `note_id` PK 与 `legacy_id` UNIQUE 两个约束，其它存储错误仍整笔回滚（存储错误应如此）。
- **F-05** → 查询词按字面匹配；越界输入具名拒绝 → `fp_search` 的 LIKE 拼接、limit 钳制、`book_ids_json` 解析 → `ESCAPE '!'`（`!`→`!!`、`%`→`!%`、`_`→`!_`）；`limit` 0=缺省 20，<0/>100 → `invalid_request`；`cursor`<0 拒；`book_ids_json` 须为非空字符串数组 → **X-22**（与独立 SQL `instr` oracle 逐值相等）、**X-23/X-23b** → 红: X-22 FAIL（`%`/`_` 命中 22 条=全部）、X-23/X-23b FAIL → 绿；probe P5b/P5c/P5f 一致 → 剩余: `limit` 是线上必填 int，显式 0 与缺省不可区分，定为缺省（已入 Spec/计划）。
- **F-06** → 预览腿须真实组件渲染读回 → 编辑器电池 vue 轨 → 新增 **P-1a～d**（点 Preview → 组件根列 DOM 读回：标记去除、`│ 引用`/`- 列表` 文本形态、`<script>`/外链图片仅为文字；无 script/img/a/iframe 节点、无 src/href/on* 属性；零 `example.com` 请求；点 Edit 回编辑、草稿逐字不变、双实例仍在）→ `editor-vue-3.log` vue **33/0/0 exit 0**（P-1 用例段 105ms）→ 如实记录: 首跑 `editor-vue-2.log` P-1a FAIL 是**用例自身定位层级错**（取到头行而非组件根列，读回空文本），修正用例后复跑绿；`editor-vue-1.log` 是版本号提升前主动中止的一次（未产出结果）→ 剩余: vm 轨不加预览用例（vm 轨 create 链基线红，预览按 §10-6 口径只以 vue 轨为证）。
- **F-07** → 预览不静默丢文本 → `fp_host.fp_preview_unlink` 的 64 次守卫 → 循环上界 4096、触顶把剩余原文整段接回、每次迭代至少消费一个记号 → **X-24**（`"x["*70+"TAIL 尾巴"`、70 链接、5000 链接后的结尾句；63 记号为对照）+ P-1a 草稿含同一尾部输入 → 红: X-24 FAIL（`x[…[` 之后无 TAIL）→ 绿 → 剩余: 无。
- **F-08** → 计划与实现一致且有修订记录 → §1/§5/SD/§6 → r3 有界修订（见上条 stage:new 记录）+ Spec NOTES-008 节同步（8277e17:端点表、标签形态、长度单位、检索口径、导入口径、删除/恢复、授权十名、组件 v0.2.0 与内容 SHA 表、验证入口）→ 当前: AC 文字逐字未改；**回到计划原形态的唯一一项** = 组件包版本 +1（0.1.0→0.2.0，Spec「组件内容变更 = 版本变更」）→ 剩余: Reader 侧重钉归 READER-013（本仓不碰）。
- **F-09** → 永久验证入口绑定被测树 → `verify_featurepack_extensions.py` 的 exe 解析、工件目录、探针工程、`AUTO_*_ROOT` → `resolve_service_exe`：`rust-workspace/auto-notes-*-back` → `.cargo/config.toml` target-dir → `debug/<成员>.exe`，并核生成 Rust 含本树 `src/back/*.at` 全部函数名且 exe 不早于生成件；失败 = `PREP_FAILED:` exit 3；删除 mtime 搜索与 `auto service --server rust` 回退；工件 = `NOTES008_ARTIFACTS` 或系统临时目录；`auto` 各仓根由环境或主检出同级布局推导 → 当前: 不带 `--service-exe` 在工作树内解析到 `generated-consumers/f3f98a9e/debug/auto-notes-55296b86-back.exe` 并 exit 0（`ext-green-final.log` 首行）；具名失败路径实跑可达（`ext-green-1.log`：`PREP_FAILED: PREP_MISSING … exit 3`，当时我把 target-dir 相对路径按 `.cargo/` 目录解析，已修为按工作区根）→ 剩余: 绑定是「函数名在场 + 时间戳」而非内容哈希；服务电池/编辑器电池的工件缺省仍为 `plan-artifacts/plan-006`（NOTES-006 既有入口，未在本计划改）。
- **F-10** → 修订前置对着持锁后的值 → `fe_state_change` 的 state/revision/scope 读取 → 读取移入 `BEGIN IMMEDIATE` + 重放判定之后（未找到/越权在事务内 ROLLBACK 后回具名码）→ 永久用例: X-12/X-13/X-17 后续状态断言仍绿；同态 `duplicate` 先于 revision 比较保持（幂等，符合计划 T-04 原文），已在 Spec 明示 → 当前: 复审亦未复现并发；本会话**未新增并发用例** → 剩余缺口: 并发下修订前置无专门时序用例（需要双写者夹具，留待并发锤类入口，不在本轮）。
- **F-11** → 断言覆盖计划原文 → X-12 补「`get` 返回 trashed 且 revision 同步」；X-06 补 33 字节单标签与非数组；X-05 之外的拒绝面由 X-23b 覆盖 → 红: X-06 FAIL（非数组被接受）→ 绿。

**本会话实跑**（工件 `fix/`）:

| 测试模块 / 实际范围 | 结果与计数 | 准备/构建 | 发现 | 测试本体 | 清理 | 总墙钟 |
|---|---|---|---|---|---|---|
| `verify_featurepack_extensions.py`（红，旧 exe 显式指定） | PASS=13 FAIL=12 exit 1（X-06/10/16/17～24 红；X-16 为 X-06 坏写级联） | 0 | — | ≈2s | taskkill 自有 PID | ≈12s |
| 同命令（绿，不带参数=绑定本树 exe，最终树） | **PASS=25 FAIL=0 exit 0** | 服务启动含在内 | — | ≈2s + 探针 setup 3.7s（X-15/X-24 共用） | 同上 | ≈10s |
| `verify_featurepack_service.py`（自管，`auto service --server rust`） | **PASS=67 FAIL=0 SKIP=0 exit 0**（`service-1.log`） | release 构建含在总时长内（未单列） | — | — | 自有 PID | 7m13s（01:58:25→02:05:38） |
| `verify_featurepack_editor.py --profile vue` | **PASS=33 FAIL=0 SKIP=0 exit 0**（29 既有 + P-1a～d；`editor-vue-3.log`） | `auto run` 生成+构建含在内 | — | P-1 段 105ms | 自有 PID | 9m32s（01:21:33→01:31:05） |
| `verify_featurepack_editor.py --profile vm` | PASS=11 **FAIL=7** SKIP=0 exit 1；7 条 = 基线红逐条相同（M-5b0/M-5a/M-6a/M-6c/M-6d/M-2a/M-2b；PASS/FAIL/BOUNDARY 行与 `reg-editor-vm-baseline.log` diff 为空）（`editor-vm-1.log`） | 同上 | — | — | 自有 PID | 26m30s（01:31:28→01:57:58） |
| `review/probe.py`（复审反例回放，新 exe） | exit 0，`probe-after-fix.log` | — | — | 数秒 | 自有 PID | — |
| 构建：`auto build -r rust --gen-only` + `cargo build -p auto-notes-55296b86-back`（dev） | 生成 exit 1*；cargo exit 0 `Finished dev` 6.4s | 生成 2m24s + 4m22s（含与生成无关的 Rust UI 工程构建错误，见下） | — | — | — | — |

\* `--gen-only` 的后端生成成功（`✓ Generated Rust server`、`generation.json` 更新），命令整体 exit 1 来自其后的 **Rust UI 工程**构建（D3D12 类型错误，与本后端无关，`auto-gen-4.log`）；后端 debug exe 随后由 cargo 增量构建产出。生成前两次失败是本会话自己的错（漏一个 `}`；`json.is_valid` 与装配签名漂移不可用），均已修。**机器占用**: 开跑时他会话在构建 ace-av（cargo/rustc 4 个，另有 plan-1142 的 rustc）——debug 增量构建 6.4s 照常执行；vm 轨在确认 cargo/rustc 为 0 后才启动。

**新增用例行为与耗时**（绿跑实测，含各自 setup；`X-15/X-24` 的探针启动 3.7s 单列、两用例共用）:

| 新/改用例 | 行为与 oracle | 实测 | ≤10s |
|---|---|---|---|
| X-17 | 单书凭据对他书既有笔记 skip/replace → 逐条 `permission_denied`、无 revision/err_detail、行字节级不变；同批合法条目 committed | 0.04s | 是 |
| X-18 | 6 种非数组根 → `invalid_request` 且 note 行不变；导入条目同形 3 条 invalid、合法 1 条 committed；`entries_json` 根非数组拒绝 | 0.15s | 是 |
| X-19 | 字节上限：30/33、emoji 32/36、query 198/200/201、note_id 64/65 | 0.11s | 是 |
| X-20 | `n-000777201`≡`n-777201`：回执与落库为规范 ID；duplicate/conflict；库内无 `n-0%` 行 | 0.05s | 是 |
| X-21 | legacy 槽被占 → 该条 invalid、同批好条目 committed、该 `n-<槽>` 未落库；20/40 位数值 invalid | 0.04s | 是 |
| X-22 | 10 个含元字符查询的命中数 = SQL `instr` oracle | 0.27s | 是 |
| X-23/X-23b | limit -1/101/1000 拒、0=缺省；7 种坏 `book_ids_json` 拒 | 0.11s | 是 |
| X-24 | 70/5000 记号后的尾部与结尾句保留（63 为对照） | 0.00s（+共用 setup 3.7s） | 是 |
| X-06（补） | 33 字节单标签、非数组 → 拒且零写 | 0.06s | 是 |
| X-12（补） | 删除后 `get.state=trashed`、revision 同步 | 0.08s | 是 |
| P-1a～d（vue） | 真实组件预览 DOM 读回 + 零外部请求 + Edit 回编辑草稿不变 | 105ms | 是 |

**复用的证据（本会话未重跑）**: vm 基线日志 `reg-editor-vm-baseline.log`（只做 diff 对照）；auto-os 联合合同 45398de（只读）。**未跑**: 统一全局回归（归最终 review/merge）；并发锤/存储追踪入口（本轮未改 NOTES-007 并发模型，F-10 的缺口已如实记）。

2026-11-28 · stage: review | review_scope: final（第 2 轮，修复后复审）| reviewer_identity/limitations: 独立子代理（与第 1 轮同一复审上下文，未参与实现；模型会话 ID 未暴露）| plan_id: NOTES-008 | plan_revision: r3 | outcome: **needs_fix**（仅余文档一致性与一项准备步骤；代码面 F-01～F-11 全部关闭）| worktree_path: D:/autostack/.wt/notes-008/auto-notes | branch: plan-008-dev | reviewed_commit: bdcb9fa1bb414f0f89e345b5787558b3e6bd96cd（派单所称 `fdcb9fa` 不存在；代码与用例 `7f890d0` → Spec `8277e17` → 计划副本同步）| base_commit: 2b4758337de4cdb0b7909987813f58ce5111789b | dependency_revisions: 无代码依赖；只读依赖 auto-os `docs/specs/communication/featurepack-v0.md` @ 45398de（其后无提交触及该文件）| spec_inputs: `docs/specs/notes/featurepack-service-and-editor.md` @ HEAD sha256 7d9968f4…031；`git diff a403584..HEAD -- docs/specs` sha256 22278eb4…bf3；计划两副本 `cmp` 相同（主检出 HEAD b32efcd）；工作树 `git status` 干净 | 工具: Python 3.14.2 · auto 0.1.0+plan-890-…-gc879b3e

**r3 修订核对**: §7 验收标准表 AC-01～09 与 r2 逐字节相同（`diff` 为空）；§1 目标仅第 3 条改写（「捕获与更新可携带标签」→「标签可写可读…经独立 `/tags` 端点」），与修订头声明一致；§5/§6/SD 表的改动均为把已交付实现形态写成定稿并补修复后边界语义，未新增能力、未扩仓库范围（`touched_goals` 仍空，auto-os 仍只读依赖）。Spec「内容 SHA 表」四个文件 sha256[:16] 与 HEAD 工作树实测逐一相符（fp_editor `4876683f6355871b`、fp_host `912ecdd0cd34a56c`、pac `2d3a5370ba7878dd`、package `c577b71b0249fba6`）；`pac.at`/`package.at` 版本均 `0.2.0`。

**机器占用**: 他会话全程在跑 `cargo test -p auto-ui-runtime --features ace-bridge …`（plan105/plan114/plan1135/widgets::tests，后段另有 `.wt/lang-1142` 的 `cargo test -p auto-lang-core`、`cargo nextest run -p ace-core --test conformance`）；两轮有界等待（321s、555s）内未出现 ≥40s 空闲窗（`review/round2/wait.log`、`wait2.log`）。本轮**未启动任何 cargo 构建**。

**本会话实跑**（工件 `D:/autostack/plan-artifacts/notes-008/review/round2/`）:

| 命令 / 范围 | 结果 | 总墙钟 |
|---|---|---|
| `python tests/basic/verify_featurepack_extensions.py`（§6 文档命令，工作树内，不带 `--service-exe`）| **exit 3** `PREP_FAILED: PREP_STALE: …debug/auto-notes-55296b86-back.exe is older than the generated Rust; rebuild` | 0s |
| 同命令 + `--service-exe <工作树 debug exe>`（01:10 构建，sha256 adbf892d…20d）| PASS=25 FAIL=0 exit 0 | 6s |
| `review/probe.py`（第 1 轮反例 P1–P9，仅改端口，原样重放）| exit 0，`probe-r1-replay.log` | 数秒 |
| `round2/probe2.py`（新反例 A1–A5 / B / C / D）| exit 0，`probe2.log` | 数秒 |
| `round2/preview_probe3.py 17895`（HEAD 的三个预览函数重新抽取，20 例）| exit 0，`preview3.out` | 启动 0.6s，单例 ≤1.6s |

被测二进制绑定的依据：debug exe 01:10:12 晚于生成 `fp_ext.rs` 01:04:40；`fp_ext.at` mtime 01:03:05，其后无改动（HEAD 相对 a403584 的后端改动只在 `fp_ext.at`；`api.at`/`db.at` 未变）。PREP_STALE 的触发是 01:59:58 `main.rs` 被重新生成（晚于 debug exe），属测试自身的「陈旧即具名失败」设计——**按文档命令原样运行在交付态工作树里不通过，需先重建 debug exe**（见 G-03）。

**新增用例耗时**（本会话实测）: X-17 0.08s · X-18 0.15s · X-19 0.11s · X-20 0.05s · X-21 0.06s · X-22 0.16s · X-23 0.13s · X-24 ≤3.7s（X-15/X-24 共用探针启动 3.7s + 断言 0.00s）；X-01～X-16 为 0.00–0.10s。P-1a～d（编辑器电池）：复用实现者 `fix/editor-vue-3.log` 的 `TIME P-1 105ms`（四项合计）。全部 ≤10s。测试内不构建：扩展电池只执行既有 exe，X-15/X-24 走 `auto service --server vm`（VM，无 cargo）。

**未跑（如实）**: `verify_featurepack_service.py`（自管生命周期走 cargo release）、`verify_featurepack_editor.py --profile vue`（pnpm + 构建，约 10 分钟）、`--profile vm`（约 26 分钟）——机器全程被他会话占用，按纪律不启动。**复用的证据**（实现者运行，非本会话；时间均晚于最终源码 mtime 01:15:34，且工作树干净，绑定到与 HEAD 相同的源内容）: 服务 67/0/0 exit 0（`fix/service-1.log` 01:58–02:05，release exe 02:00:49 构建）；vue 33/0/0 exit 0（`fix/editor-vue-3.log` 01:21–01:31）；vm 11 PASS / 7 FAIL（`fix/editor-vm-1.log` 01:31–01:57），其 PASS/FAIL/BOUNDARY 行与 `reg-editor-vm-baseline.log` **逐行相同**（`cmp` 通过；两日志仅 start/end 两行不同）——「相对基线零回归」断言属实。修复前红：`fix/ext-red-before-fix-3.log` 12 FAIL（旧 exe），新用例确有判别力。

**第 1 轮 findings 关闭裁定**（反例重放结果）:
- F-01 **关闭**: 仅授权 B 的凭据对 A 的笔记 skip/replace 均回 `permission_denied`，零写、无 revision；前导零形态 `n-0001`、已回收站笔记同样被拒。
- F-02 **关闭**: `tags_json` = `"abc"`/`5`/`{}`/`not json`/`null` → `invalid_request`，revision 不变；导入条目同形 → 逐条 `invalid`。
- F-03 **关闭**: 33–99 字节 CJK 标签被拒、30 字节通过；query 201 字节被拒、200 通过；note_id 64/65。补充核实：正文 16384 个 CJK（49152 字节）与 16384 个 emoji 均被拒，「正文上限 16KiB」按字节成立。
- F-04 **关闭**: `n-000500003` 规范化为 `n-500003` → `conflict`；同批 `n-600001`+`n-000600001` → committed+duplicate，不再整笔 `storage_unwritable`；数值 >18 位 → 逐条 `invalid`；外部键占槽后同批 `n-<槽>` → 逐条 `invalid`，其余条目照常提交，后续 capture 取号正确。
- F-05 **关闭**: query `%`/`_`/`!`/`!!`/`!%`/`a!b`/`\`/`%_`/`[br]`/`a](b)`/`Äbc` 共 20 例与独立 `instr` oracle 全部一致；limit -1/101/1000、cursor -1、非数组或非字符串元素 `book_ids_json` 均 `invalid_request`，limit 0 = 缺省 20。
- F-06 **关闭**（证据复用）: vue 轨 P-1a～d 为真实组件点击 Preview 后 DOM 读回，33/0/0。
- F-07 **关闭**: 单行 5000 个 `[`、4095/4097/5000 个链接、16384 字符满正文、多行各 70 链接、引用行 65 链接——尾部全部保留；超过 4096 记号后剩余原文整段接回（与 Spec 声明一致）。
- F-08 **关闭**: r3 已把标签端点/第十名、组件本地开关、包版本 0.2.0、search 条目整段 `body`、`revision?` 被忽略等写成定稿。
- F-09 **关闭（带 G-03 准备步骤）**: 不再按 mtime 选别处 exe、不再回退 `auto service`、工件落临时目录；缺失/陈旧给具名 exit 3。
- F-10 **关闭（代码检查）**: `fe_state_change` 的 state/revision/scope 读取已移入 `BEGIN IMMEDIATE` 之后；同态先于 revision 比较已写入 Spec。无并发时序用例——在合同内可接受（属新增用例，非 AC 要求）。
- F-11 **关闭**: X-06 增超长单标签与非数组；X-12 断言 `get` 返回 trashed 且 revision 同步。

**acceptance_results**: AC-01 pass（X-02～05、X-22、X-23 + probe C）· AC-02 pass（X-07～11、X-17、X-20、X-21 + probe A）· AC-03 pass（X-06、X-18、X-19 + probe B）· AC-04 pass（X-15/X-24 本会话 + P-1 复用证据）· AC-05 pass（X-12/X-13 + 第 1 轮 P6/P8 重放）· AC-06 pass（X-14 + P8 重放：五新端点 × 旧五名/未知/空凭据/错版本）· AC-07 pass（X-16 本会话；服务/vue/vm 为复用证据）· AC-08 不授予（见下）· AC-09 归 merge。

**findings**:
- **G-01（中，须修，文档；AC-08 / T-07）auto-os 联合合同与 r3 实现冲突。** 发现: `D:/autostack/auto-os/docs/specs/communication/featurepack-v0.md` 第 158 行仍写 import「逐条 `receipts[]（committed|duplicate|conflict|invalid）`；…越权在业务前拒绝」，而 r3 实现（X-17、probe A2）是 `ok:true` 且逐条回 `permission_denied`；第 157 行 search 条目字段缺 `state`。不变量: 联合合同须描述当前行为（计划 r2 ① 已授权随本计划交付更新该文件）。受影响路径: Reader（READER-011）按合同解析导入回执时遇到未声明的 `permission_denied` 状态。建议: 在 auto-os 同步该两行（只增/改形态行，不改 `notes.fpack/1` 与既有拒绝语义），并补一次内容核对。
- **G-02（低，合同澄清，建议随 G-01 一并定稿）**: (a) `replace` 不改 `book_id`——全权凭据用 `book:B` 的来源覆盖 `book:A` 的笔记后，`get` 返回 `book_id=book:A` 而 `source.book_id=book:B`（probe A1；授权门按行的 `book_id` 判定，无越权）；Spec 未说明此形态。(b) 导入回执对越权既有行回 `permission_denied`、对不存在 ID 回 `committed`，两者可区分，即「`permission_denied` 不泄露该笔记的任何事实」的表述偏强（可探测越权笔记 ID 是否存在）。
- **G-03（低，准备步骤，merge 前须做）**: 交付态工作树里 §6 文档命令返回 `PREP_STALE`（exit 3）——debug exe（01:10）早于重新生成的 `main.rs`（01:59）。需 `cd rust-workspace && cargo build -p auto-notes-55296b86-back` 后按文档命令重跑扩展电池并留日志。本轮的 25/25 是用显式 `--service-exe` 得到的。另: 绑定检查是「函数名在场 + 时间戳」，`.at` 改了而未重新生成时不一定能发现——在合同内可接受，列为改进项。
- **非阻断观察**: 单行超 4096 个记号后剩余原文保留但 Markdown 记号不再去除（已在 Spec 声明）；16KB 全为链接/`[` 的病态正文在 VM 探针里 0.6–1.6s；CRLF 正文预览出现 `\r\r\n`（空行加倍，纯显示）；空白字符串标签与重复标签被接受（Spec「非空」字面内）；来源 7 键字段上限按字符数——NOTES-006 Spec 未写单位，NOTES-008 节已明示按字符，**合同内可接受**；导入条目缺 `tags_json` 回 `invalid`、`limit` 缺省 20 均已写入 Spec，**合同内可接受**；Spec 内 NOTES-006 的旧组件 SHA 表（0.1.0）与 r3 新表并存，建议把旧表标为历史。
- **流程记录**: 派单 HEAD 写 `fdcb9fa`，实际为 `bdcb9fa`。

**pending_closeout_gates**: G-01 文档同步后做内容核对（无需重跑产品测试）；G-03 重建 debug exe 后按文档命令重跑扩展电池；服务/vue/vm 三电池本轮为复用证据，修复提交若只动 auto-os 文档则无需重跑，否则在新冻结基线上重跑受影响者。| affected task_ids: T-07（G-01）、T-06（G-03）；T-01～T-05 的代码关闭结论保留 | next: work（同步 auto-os 合同两行、重建 debug exe 并重跑文档命令）→ review 文档级复核

2026-11-28 · stage: work | plan_id: NOTES-008 | plan_revision: r3 | outcome: **pass**（execution_done；第 2 轮复审 G-01～G-03 处置） | worktree_path: D:/autostack/.wt/notes-008/auto-notes | branch: plan-008-dev | base_commit: 2b47583 | code_commit: 7f890d0→8277e17→bdcb9fa→**c238d31**（本轮仅 Spec 澄清；代码未变） | dependency_revisions: auto-os 联合合同 45398de→**babcc63**（本轮同步，只增不改） | task_ids: T-00～T-07 完成；T-08 待 review/merge | evidence: **G-01（联合合同同步）**：`auto-os/docs/specs/communication/featurepack-v0.md` search 条目字段补 `state` 与 limit/`book_ids_json` 拒绝口径；import 逐条回执补 `permission_denied` 并写明「来源书或既有行的书不在授权范围 → 该条 permission_denied、不出 revision/正文、同批其余照常提交」；追加 NOTES-008 r3 澄清段（授权门看既有行的书、`n-<数字>` 去前导零、`replace` 不改行 `book_id`、`permission_denied` 与 `committed` 可区分）。提交 `babcc63`（主检出只提交该文件）。**G-02（Spec 澄清）**：`docs/specs/notes/featurepack-service-and-editor.md` 把「不泄露该笔记的任何事实」改为「除『该 ID 已存在』外不泄露其他内容；与 committed 可区分」，并写明 replace 不改行 book_id（`c238d31`）。**G-03（准备步骤）**：`AUTO_ALLOW_PARTIAL_DB=1 auto build -r rust --gen-only` 重新生成（其后的 Rust UI 工程构建报错为既有、与后端无关）→ 在 `rust-workspace/` 内 `cargo build -p auto-notes-55296b86-back` exit 0（6.3s）→ debug exe 02:36 → 按 §6 文档命令**不带参数**重跑 `python tests/basic/verify_featurepack_extensions.py`：**TOTAL PASS=25 FAIL=0 exit 0**，日志首行 `service-exe: …3f98a9e\debuguto-notes-55296b86-back.exe`（绑定本树，不再是 PREP_STALE）。日志 `plan-artifacts/notes-008/fix/{gen-only-final,cargo-final,ext-doc-command-final}.log`。本轮未改任何代码，故未重跑服务/编辑器电池（沿用修复轮 `fix/service-1.log` 67/0/0、`editor-vue-3.log` 33/0/0、`editor-vm-1.log` 与基线逐行相同）。 | blockers: 无 | next_responsible_role: review（第 3 轮，文档级）

2026-11-28 · stage: review | review_scope: final（第 3 轮，文档级复核 + 文档命令重跑）| reviewer_identity/limitations: 独立子代理（与第 1、2 轮同一复审上下文，未参与实现）| plan_id: NOTES-008 | plan_revision: r3 | outcome: **pass** | worktree_path: D:/autostack/.wt/notes-008/auto-notes | branch: plan-008-dev | reviewed_commit: 8843ca41419c2500ecbcade3d68aff2403faf13d（代码与用例 `7f890d0`；Spec `c238d31`；相对第 2 轮 `bdcb9fa` 只多 Spec 6 行与计划副本，`src tests` diff 为空，`fp_ext.at` 与 `bdcb9fa` 相同）| base_commit: 2b4758337de4cdb0b7909987813f58ce5111789b | dependency_revisions: auto-os `docs/specs/communication/featurepack-v0.md` @ babcc63113e8dd565d53fde35d32ed1597bdafde（auto-os HEAD 祖先；该提交只改这一个文件）| spec_inputs: notes Spec @ HEAD；组件 SHA 表四文件 sha256[:16] 复核仍为 `4876683f6355871b`/`912ecdd0cd34a56c`/`2d3a5370ba7878dd`/`c577b71b0249fba6`；计划两副本 `cmp` 相同（主检出 `b33b852`）；工作树 `git status` 干净

**① 文档与实现一致性**（逐句对照第 2 轮 `round2/probe2.log` 的实测）:
- auto-os search 行：条目字段含 `state`；「`limit` 缺省 20、越界与非数组 `book_ids_json` 为 `invalid_request`」——与 probe P5b/P5c（-1/101/1000 → `invalid_request`，0 → 缺省；`5`/`{}`/`not json`/`null`/`[""]` → `invalid_request`）一致。
- auto-os import 行：信封 `ok:true` + 逐条 `permission_denied`；「来源书或既有行的书不在授权范围 → 该条 `permission_denied`（不出 revision/正文），同批其余条目照常提交」——与 probe A2、第 2 轮 `probe-r1-replay.log` P1a/P1b/P3 batch、X-17 一致。
- auto-os「r3 澄清」三条：`n-<数字>` 去前导零视为同一 ID（P3：`n-000500003` → `n-500003` conflict）；`replace` 不改行 `book_id`、`get` 返回的书可能与来源书不同（A1：`book_id=book:A`、`source.book_id=book:B`）；`permission_denied` 与 `committed` 可区分、除存在性外不泄露——均与实测一致。
- notes Spec G-02 两处改写与 auto-os 同义，二者之间无冲突；与 AC-01～07 文字无冲突（AC 表未动）。
- 非阻断措辞提示：两处「调用方如需一致应删除后重建」——删除是软删除（state=trashed），行仍占用该 `note_id`，同 ID 再导入会得到 `conflict`/`duplicate`（第 2 轮 probe A4）；重建须换 ID。「删除后重建」读起来像同 ID 可重建，建议 merge 前顺手改为「换新 ID 重建」，不影响本轮裁定。

**② 文档命令重跑**（本会话，工作树内，不带任何参数、不设任何环境变量）: `python tests/basic/verify_featurepack_extensions.py` → 首行 `service-exe: …\f3f98a9e\debug\auto-notes-55296b86-back.exe`，**PASS=25 FAIL=0 exit 0**，墙钟 7s，不再是 `PREP_STALE`（`review/round3/ext-doc-cmd.log`）。被测 debug exe 02:36:08 构建（sha256 fec46a2e…b938），晚于重新生成的 `main.rs` 02:34:35 与 `fp_ext.rs` 01:04:40；生成 `fp_ext.rs` 含 `permission_denied`/`fe_utf8_len`/`ESCAPE` 标记。G-03 关闭。用例耗时：X-01～X-23 为 0.00–0.28s，X-24 含共用探针启动 3.9s，P-1 四项 105ms（复用）——全部 ≤10s，本轮未发现新的计时问题。本轮未启动任何构建；机器上他会话有 2 个 cargo/rustc 进程，不影响本电池（不构建）。

**③ AC 与范围**: §7 AC-01～09 与 r2 逐字节相同（`diff` 为空）；§1 目标自 r3 以来未再改动；`touched_goals` 仍空；auto-os 改动限于用户 r2 ① 授权的联合合同文件，且只改形态/说明行，`notes.fpack/1`、health、既有拒绝语义未动。

**第 2 轮 findings**: G-01 关闭（`babcc63`）；G-02 关闭（`c238d31`，附上述措辞提示）；G-03 关闭（本轮文档命令 exit 0）。

**acceptance_results**: AC-01～07 pass——扩展电池 25/25 为本轮在新 debug exe 上的实跑；探针证据沿用第 2 轮（代码未变：`fp_ext.at`、`fp_editor.at`、`fp_host.at` 的 blob 自第 2 轮以来相同）；AC-04 的 P-1 真实组件用例与 AC-07 的服务 67/0/0、vue 33/0/0、vm 相对基线零回归为**复用**的实现者证据（第 2 轮已核：运行时间晚于最终源码、vm 状态行与基线逐行相同），本轮未重跑。AC-08 pass。AC-09 归 merge。

**pending_closeout_gates**（merge 所有）: 服务电池、编辑器电池 vue/vm 两轨的统一回归沿用 `plan-artifacts/notes-008/fix/` 的同基线证据，若 merge 前代码再变则须在新冻结基线重跑；Spec 状态由 proposed 转 canonical、`.next-id`、计划归档与 plan-artifacts scope 清理按 merge 规程。| findings: 无阻断项；一条非阻断措辞提示（「删除后重建」）| next: merge（AC-09）。本回执同时把计划 `status` 置为 `reviewed`；工作树副本未改，两份计划自此只差本回执与状态行。

2026-11-28 · stage: merge | plan_id: NOTES-008:r3 | outcome: pass（prepared → landed → canonical_verified → archived；cleaned 见下一条） | reviewed_commit: 8843ca4（代码 7f890d0 / Spec c238d31）；reviewed 之后仅 1 个文档后代 f1e7ac8（Spec 一处措辞 + 计划副本，`src tests` diff 为空），与复审第 3 轮的非阻断提示对应，故以其为交付候选 | delivery_commit: **8a6b623**（main 线性尖端；`git merge --ff-only`，无合并提交） | checkpoints: **prepared**——主检出干净、工作树干净；变基 `plan-008-dev` → main（main 侧为复审/同步产生的 8 个仅计划文件提交）：`git range-diff 349af1d..f1e7ac8 main..8a6b623` 中代码/Spec 提交 6 个逐个 `=`（b2bc109→d8a8c29、984abe4→668ad49、0b6b940→dffc8d4、7f890d0→08bec1b、8277e17→76acfaf、c238d31→07a77cf），11 个仅计划文件的提交内容已在上游（dropped）；`git diff f1e7ac8 8a6b623 -- . ':!docs/plans'` 为空（树内容逐字节一致，计划文件取主检出副本）。范围证据 `plan-artifacts/notes-008/merge-range-diff.txt`。**landed**——auto-notes main 尖端 = 8a6b623，无 merge commit。**canonical_verified**——`docs/specs/notes/featurepack-service-and-editor.md` 在 main@8a6b623：sha256 `d1141138b3591d21c91c8ad55acd6153de24225d1c68173b8a06dabb69149625`（375 行，含 NOTES-008 节）；auto-os 联合合同 `docs/specs/communication/featurepack-v0.md` @ `e1ab981`（45398de→babcc63→e1ab981，只增不改）；组件包版本 0.2.0（`pac.at`/`package.at`）。**archived**——本文件移至 `docs/plans/archived/008-featurepack-extensions.md`，`status: archived`，T-00～T-08 共 9 项，completion_kind: delivered。**合并期门**：代码自 7f890d0 起未变（range-diff `=`），沿用同一代码基线上的证据——扩展电池按 §6 文档命令（不带参数）**25/25 exit 0**（work 轮 `fix/ext-doc-command-final.log` 与复审第 3 轮各跑一次）；服务 67/0/0、编辑器 vue 33/0/0（修复轮 `fix/service-1.log`、`fix/editor-vue-3.log`）；编辑器 vm 11 PASS/7 FAIL 与基线逐行相同（`fix/editor-vm-1.log`；用户裁定零回归即可，7 条基线红另立计划）。新增用例计时均在 ≤10s 内（X-17～X-23 0.05–0.16s；X-24 含探针启动 3.7–3.9s；P-1a～d 合计 105ms）。本合并会话未新增用例、未跑测试（复用上述证据）。**落地观察**：主检出里的生产态产物（release 服务、前端 bundle）未随合并重建——不在本次授权的交付范围内，属部署观察。

2026-11-28 · stage: merge | plan_id: NOTES-008:r3 | outcome: **pass**（cleaned；合并全部检查点闭合） | cleaned: 变基后的工作树 `D:/autostack/.wt/notes-008/auto-notes` 在移除前 `wt-guard.ps1` = clean（此前被拦两类重解析点并已处理：pnpm 在 `node_modules` 内自建的 junction——依赖目录随工作树删除；`deps/stylekit`、`deps/themes` 两个指向工作树内部 vendor 的符号链接——只删链接本身，vendor 目标完好）；`git worktree remove` + 删除已合并分支 `plan-008-dev`（`merge-base --is-ancestor` 确认已全部在 main）；组目录已空并移除。证据暂存区 `plan-artifacts/notes-008/`（65MB，含 fix/、review/、merge-range-diff）在要点并入本文件后**整域删除**；注册表 `.retention/policy.json` 追加 `notes-008` = deleted-at-merge。构建中间件（generated-consumers 下的 debug/release exe）随工作树生命周期处理，未回收。主检出 `git status` 干净。 | next: done（READER-011 依赖本交付，需重钉到 8a6b623 后复跑其共享腿）

## 10. 待澄清事项

1. **auto-os 联合合同样例表（已裁定：更新）**：T-07 交付时一并提交
   `auto-os/docs/specs/communication/featurepack-v0.md` §5 的小修订（四条新端点 + tags 字段），
   授权已获（用户 2026-11-27）。该修订只增样例/形态行，不改 `notes.fpack/1` 与任何既有拒绝语义。
2. **`note_id` 命名空间（已裁定：收窄）**：见 §5 T-00(a) 定稿规则。
3. **检索规模（已裁定：不引入 FTS5）**：T-00 探针数字——5 万条真实文本下单次检索（分页+总数）
   130–230ms；用户裁定按建议不引入 FTS5，用 LIKE + 上限（query ≤200 字节、limit 1..100），并在
   Spec 记重评阈值（笔记量 >10 万或单查 >500ms）。
4. **编辑器电池（vue 已绿，vm 待定性）**：vue profile **29/0/0 exit 0**（2026-11-27 晚）。此前
   「npm 源不可达」的诊断更正为三层环境预置问题（pnpm 并发 `UND_ERR_DESTROYED`、生成物
   `package.json` 残留旧 `file:` 路径、worktree 缺 `tests/node_modules` 与 chromium 1255），见 §9。
   剩余：vm profile 两条 create 链 FAIL + 超时，当次机器被他会话构建占满——空闲后复跑；仍红则
   对基线 `2b47583` 对照定性。未定性前 T-05/T-06 保持未勾选。
6. **编辑器电池 vm 轨基线红（已裁定：采纳 (a)，2026-11-28）**——以「相对基线零回归 + vue 29/0/0 + 扩展 16/16 + 服务 67/0/0」作为 T-05/T-06 关闭依据；基线 7 条红另立计划。原文留档：：`--profile vm` 在基线与本计划分支上同为 11 PASS / 7 FAIL（失败集逐条相同，均为 create 链的检查点/存储故障/重启恢复腿）。这不是本计划的回归，但 T-05/T-06 的字面关闭条件（vm exit 0）因此无法由本计划满足。选项：(a) 以「相对基线零回归 + vue 29/0/0 + 扩展 16/16 + 服务 67/0/0」作为 T-05/T-06 的关闭依据，基线 7 条红另立计划处理（建议）；(b) 坚持字面条件，先另立计划修好 vm 基线红，本计划保持未闭合。
5. **检索规模（历史记录）**：T-00 有界探针给出数字（笔记量、单查耗时、最坏查询），随探针
   报告回填 §4；LIKE 全表是否够用、或需 FTS5/另立索引计划，由用户看了数字后定。探针前不得
   先落检索实现。
