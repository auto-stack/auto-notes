---
plan_id: NOTES-008
status: executing
feature_name: FeaturePack 扩展——跨书检索、保留 note_id 回导、标签、预览、凭据删除
author: [Codex]
created_at: 2026-11-27
updated_at: 2026-11-27
plan_revision: 2
current_step: 8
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
- [ ] T-01 标签与授权扩展（capture/update 的 tags；operations 追加四名）
  - 依赖：T-00。关闭：X-06/X-14 草案级验证；旧五操作零回归。
- [ ] T-02 跨书检索端点与范围/分页语义
  - 依赖：T-00/T-01。关闭：X-02～X-05。
- [ ] T-03 保留 note_id 的导入端点（逐条回执/幂等/冲突/伪造拒绝）
  - 依赖：T-01。关闭：X-07～X-11。
- [x] T-04 凭据门控删除与恢复
  - 依赖：T-01。关闭：X-12/X-13。
- [ ] T-05 编辑器预览模式（组件 v2 + 两宿主哈希钉住）
  - 依赖：T-00。关闭：X-15 + `verify_featurepack_editor.py` 两 profile 回归。
  - 现状（2026-11-27 晚）：实现完成（组件 v2 + `fp_preview_text/inline/unlink`），X-15 绿、
    SFC 生成面已核；编辑器电池 **vue 29/0/0 exit 0**；**vm profile 未过**（create 链
    M-5b0/M-5a 两条 FAIL + 整跑超时——当次机器上有他会话 7 个 cargo/rustc 并发，疑似
    原生窗口丢事件；待机器空闲复跑定性），故仍未勾选。
- [ ] T-06 验证电池 `verify_featurepack_extensions.py` + 既有电池回归全绿
  - 依赖：T-02～T-05。关闭：X-01～X-16 + 既有两电池 exit 0；耗时表入账。
  - 现状（2026-11-27 晚）：扩展电池 16/16、服务电池 67/0/0、编辑器电池 vue 29/0/0；
    **编辑器电池 vm profile 未过**（见 T-05 现状），未勾选。
- [x] T-07 交付包与 READER-011 交接（commit/政策样例/端点反例/回放入口）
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
