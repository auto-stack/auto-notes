---
plan_id: PLAN-010
status: archived
feature_name: "M3 C03 · Notes 同版服务、中文编辑与重开恢复"
author: [Codex]
created_at: 2026-12-20
updated_at: 2026-12-21
plan_revision: 2
supersedes_spec_components: []
new_spec_components: []
touched_goals: []
affects: [auto-notes/notes]
current_step: 6
total_steps: 6
---

# PLAN-010 · M3 C03 · Notes 同版服务、中文编辑与重开恢复

## 0. 变更摘要

**Spark 主办。** 为首份集成镜像交 Notes 同源候选，验证真实服务、中文输入及写入失败后的数据恢复。

## 1. 目标

同一条笔记可经四种入口编辑、搜索、保存、重开。上传的附件可读回，失败不覆盖旧值。

## 2. 架构方案

工程开发与安装发布按不同模式启动，跟踪实际后端、数据库、XDG 数据根和资源进程。保持原有 revision 及并发更新合同。

## 3. 技术栈

Notes、Rust、SQLite、FeaturePack、输入法、文件与 HTTP 服务。Spark 使用 Linux ARM64 原生工具。开发包按实际架构、宿主及进程身份取证。

## 4. 需求分析与背景调查

[联合排期](../../../../auto-lang/docs/design/strategy/v06-m3-delivery-roadmap.md#wave-3) · [状态与执行顺序](../../../../auto-lang/docs/design/strategy/v06-m3-m35-execution.md) · [当前合同](../../specs/notes/standalone-runtime.md)。规划时 auto-notes 为 `d58f3bcb68`，语言仓为 `00145dec1b`，UI 为 `8d42e2d4df`，AutoOS 为 `cddc39e38b`。开工时重新核对实际采用提交、依赖锁与活动写入者。

[NOTES-009](../../reports/plan-009.md) 四格在 Spark 通过，OS 仍固定 `78d2b4a77a`。`d3085c8` 修复侧栏，`d58f3bcb68` 又更新编辑器。须对照 `src/front/sidebar.at`、`src/front/components/fp_editor.at` 和 [服务合同](../../specs/notes/featurepack-service-and-editor.md)。

**前置和交接。** 按 Notes 实际工具和服务组合验证，先向 D04 交包版本、库、服务和数据根。开发态不依赖 B06、B07、D04 或 C02 回传。

**本案归档边界**　按用户 2026-12-21 的分工，Spark 在 Linux/ARM64 完成本案实现与实际验证。涉及 Aunix/ARM64 的应用验收由 Spark 的 OS-105 集中执行（KVM/QEMU），按清单和适用范围收件。Windows/x86-64 和 Aunix/x86-64 分别由 Win 端验收。四种结果按系统与架构分列。

本案在 §9 或正式报告中给出提交、工具与依赖锁、可复建输入、命令、逐项预期和实测、首败与剩余项。核 [分平台交接表](../../../../auto-lang/docs/design/strategy/v06-m3-m35-execution.md#handoff) 中的接收计划和键后，可独立复审、合入及归档，无需下游运行或回签。缺少本机必验证据、真实失败未处置或未通过复审仍阻断本案。下游失败阻断对应验收和签收，具名回交修复并按同版重测。

- **C03-A** → [UI-261 · B06](../../../../auto-ui/docs/plans/261-m3-desktop-input-and-file-services.md)、[OS-106 · D04](../../../../auto-os/docs/plans/106-m3-first-integrated-image.md)、[OS-107 · C02](../../../../auto-os/docs/plans/107-m3-counter-installed-matrix.md)、[OS-109 · J02](../../../../auto-os/docs/plans/109-m3-installed-system-acceptance.md)。UI-261 核输入与文件服务，OS-106 装 Notes 并核服务、数据根和库。OS-107 核四格中文预编辑、取消、保存、搜索、附件、冲突拒写与重启恢复，连同 Counter 交八格。OS-109 核同版回归。
- 本产品阶段件交 [OS-105 · S5b](../../../../auto-os/docs/plans/archive/105-m35-spark-apps-acceptance.md) 核 ARM64 来宾（S5b-K），由 [UI-278 · W3a](../../../../auto-ui/docs/plans/278-m35-windows-ui-desktop-acceptance.md) 和 [OS-102 · W3b](../../../../auto-os/docs/plans/102-m35-aunix-wayland-acceptance.md) 分别验 S5b-W 与 S5b-A 的适用项。

## 5. 详细设计

1. 区分显式目录、XDG 默认目录和历史数据。核实际存储进程读写位置，避免测试模式或工程目录成为发行数据根。
2. 同一保存意图重复提交、两个编辑意图竞争、拒写与恢复分别检查正文、revision 和草稿。用临时中文文本附件核资源进程。
3. 新旧入口交替打开同一测试副本，查侧栏、搜索定位与服务清退。

### 规范增量

SD-01 · 沿用 `docs/specs/notes/standalone-runtime.md`，本案验证既有合同，无新增公共行为。AC-02、03 的结果记入报告。若需要改变接口或扩大支持范围，先交责任仓复核并修订计划。

路线状态跟随实际证据更新，开发机、安装机及未执行项分列。历史归档保持原验收范围。

## 6. 测试设计

执行记录见 §9。按原配置记录主机、命令、退出码、实际分母、耗时、原始失败、重放、排除、产物摘要与回收。无样本、缺件或未触达业务保持待验。

按 [Spark Notes 指南](../../guides/spark-notes.md) 用 `python3 -B tests/basic/verify_spark_notes.py --help` 核所需输入，分别走 `--mode override` 和 `--mode xdg`，在独立副本执行。以本机 AV 工程和 A2R 开发包分别跑独立窗与 RQ，逐格记录业务结果、进程、窗口和端点，阶段件随到随交 OS-105。

- **V-01**　核对产品与 OS pin，确认实际 AV、A2R、资源服务和 DB，另以错误配置验证不会误用旧库。
- **V-02**　独立窗和 RQ 各测中文预编辑、取消、提交、保存、按关键词定位、附件读回。切焦点不串字。
- **V-03**　普通用户拒写后原文、revision、草稿仍在，恢复可重试，陈旧版本不能静默覆盖。
- **V-04**　本机四格关窗重开并重启应用回读，核数据库、资源端口、句柄释放、服务缺失与恢复，保留真实 IME、附件与焦点证据。

## 7. 验收标准

- AC-01 · work · V-01 核清来源、实际入口、依赖与原失败，具备可复建输入。
- AC-02 · work · V-02 四格均可见预期正文和正确附件，搜索及焦点准确。
- AC-03 · work · V-03、04 四格保存与恢复可重演，拒写不损坏正文、revision 或草稿，资源回收可核。
- AC-04 · review · 独立复核 Spark 实际生产与消费路径、差异、负控、SD-01 与移交的完整性。
- AC-05 · merge · 核本机冻结版本和影响集，合入后核报告、规范、交接清单、归档、材料与专树清理。

## 8. 执行步骤

复用独立 auto-notes 开发检出，按产品仓规则维护唯一写入点，不在 AutoOS 组合子模块开发。材料登记到 `~/autostack/plan-artifacts/plan-010/auto-notes/`，按机器和轮次隔离，原始日志不入库。禁止在树内建链接，清理前按仓规做归属与守卫检查。

- [x] T-01 · work · 核 §4 前置，核 pin 与两条数据路径。 V-01，AC-01。
- [x] T-02 · work · 接 T-01，提供可打包的源及服务清单，复测编辑搜索。 V-02，AC-02。
- [x] T-03 · work · 接 T-02，复核写入竞争与拒写恢复。 V-02、03，AC-02、03。
- [x] T-04 · work · 接 T-03，补齐本机四格业务和重开记录，交镜像输入。V-04，AC-03。
- [x] T-05 · review · 接全部 work，独立核 §7，记录于 `docs/reviews/plan-010.md`。AC-04。
- [x] T-06 · merge · 接 T-05，在冻结提交验证并交 `docs/reports/plan-010.md`，更新排期引用，归档和守卫清理。AC-05。

## 9. 复审记录

### 修订前记录（以下旧排期按本节末尾的修订执行）

2026-12-20 · stage: new · r1 · outcome: pass · 仅完成规划。next: work，待执行授权。§1～8 以获准时本文件的 Git 版本为准。未开工，V-01～04 未执行。

2026-12-20 · stage: work · NOTES-010 r1。用户分派本案，按 §0～8 实施。唯一写入位 /home/zpm/autostack/auto-notes，main，基线 71c4b2633e6d1f3da5d54fa20c44a8e3eee7403e，单 worktree，无他人未提交改动。P=/home/zpm/autostack/plan-artifacts/plan-010/auto-notes，已登记 .retention/policy.json（owner NOTES-010 / ZCode Spark）。全机构建与测试前查占用，首批等 OS-105 真窗验证 60s 后开工。开发构建 rustc 1.100.1 (20ddd0171) aarch64-unknown-linux-gnu，dev，-j5，无 release。

### 2026-12-20 · work · T-01 · V-01 · AC-01

- **采用版本。** 产品 main 71c4b26，src 树 afcf38d5ba12cb66ff76d4efc0b9b97ce2eac6e2，pac ffc3c8f5989ea6bb07e8b1a2739f73778da7a566。OS main 已到 050f4388f3，apps/auto-notes gitlink 仍为 78d2b4a77a9a604708bd6cd4eeda03ebf69538b2（树 d481fac5），src 树 4dbf016684a900aaef972927611c1680b09f939d。两者差 4 个文件：src/front/sidebar.at（d3085c8，原生侧栏列宽）、src/front/components/fp_editor.at 与 pac.at、package.at（d58f3bc，notesfp 0.2.1 草稿投递）。back、editor、notes_store、types 相同。D04 若沿用 OS 现 pin，安装件不含这两项修复。
- **工具链。** OS 只固定应用子模块，不固定工具仓。本轮主检出：auto-lang 0942221597、auto-ui a084f29692、auto-man 2962261db9、auto-web 10db13179a、auto-down 48cd962fb、Todo 6333ada05566。全部用 git archive 取已提交字节，清单见 P/inputs.txt 与 P/inputs0.txt。auto-web 有 1 个未跟踪文件，未参与。
- **两条数据路径。** `src/back/repository.at:48` 的 `data_dir()` 依次读 NOTES_DATA_DIR、APPDATA、XDG_DATA_HOME、HOME/.local/share，再追加 /auto-notes/data。`auto-os host/desktop/src/linux_pkg.rs:854` 对 app_id notes 或 015-notes 在未设或空 NOTES_DATA_DIR 时注入 `plan.data_dir`，即 `$XDG_DATA_HOME/autoos/notes`，默认库为 autoos/notes/inbox.db。故开发/独立启动的默认库 auto-notes/data/inbox.db 与安装态默认库不是同一份：OS 启动器启动时不读取历史 auto-notes/data，只有显式 NOTES_DATA_DIR 才共用。已有数据的迁移不在本案范围，交 OS-107/109 决策。
- **服务拓扑。** pac.at 声明 api rust、daemon 015-notes（默认 17819）。A2R 多单元 rust-ui 包把 API 与仓储编入 ELF，build-record 的 services 为空，不要求独立服务在线。独立 015-notes HTTP 服务是 FP 宿主与资产上传的另一个入口。
- **现场条件。** Aunix 来宾（x86_64，visus）在线，当前系统无 ui-desktop，无 autoos 包根与数据目录，仅 /tmp 下有早期计划的 autonix-notes 残留。OS-106 D04、OS-107 C02 均 drafting 0/6，尚无含 Notes 的安装机。MAN-009 B07 executing，OS-105 正在 Spark 跑真窗。

### 2026-12-20 · work · T-02 · V-01/02 · AC-01/02

**主线工具链不能编译 Notes。** 按当前主检出发射（auto-ui a084f29692），emitter 为 rust-ui，source 330c26a2c74ba0dfcaf7cb915911293ad7bd78e154cd35f95bc2887ca4c0fb1d，生成的 main.rs 为 c8e8a4eee8c2…。原生 crate 编译 105.716s 后 rc101，5 个错误：`for t in n.tags { if t == .active_tag }`、`e == n.folder`、`tg == t` 被发射为 `&String == String`（E0277，src/front/notes_store.at 的 377、345、2092 行等），`tg != t` 被发射为 `tg.as_str().unwrap_or_default() != t.as_str()`（E0599，2207 行）。notes_store.at 自 938760e 起未改，差异来自 auto-ui 的 314dcac5（UI-284）与 3150507e（UI-285）。证据在 P/gen-ui-a084f296-regression 与 native-build-ui-a084f296.err。未在本仓或 UI 仓修改发射器，交 auto-ui 主责。

**改用 NOTES-009 的固定工具链制备候选。** auto-ui c2234fef024b16a32e615615f80cc63ced8b63bc、auto-lang 6fa63e219dfdfcbc88a9a9011cb82c95f01eddeb、auto-man 664b9adc64e0fd4661a1d76222cf9c3a53658d07，auto-web 10db13179a、auto-down 48cd962fb、Todo 6333ada05566 不变，镜像在 P/src0（inputs0.txt）。工具 SHA-256 依次为 auto-ui-tool 2226333b06bc431db7f92adc118f345f2a0078a1aed49338108dbf7080c34a20、emit-aunix-a2r-app 778c4a617a9dcbee68efa2cf60a506a1daa30bd961b94b39fbdcdb3b3612f823、auto 2cbdd3745fad69f28ad0224edaaf2587bfaaa27c0079ea249e5dc31762608303。

|步骤|耗时|结果|
|---|---:|---|
|auto-ui-tools 两个 bin（主线 a084f296）|113.556s|rc0，工具 071d8dfc…、b24166ca…|
|auto（主线，auto-man 锁离线解析）|49.421s|rc0，26b43d89…。锁差仅新增语言仓路径 crate ace-frontend-autoparser、ace-source-ast，无 registry 版本变化|
|主线 emit|27.725s|rc0|
|主线原生编译|105.716s|rc101，5 错误|
|auto-ui-tools 两个 bin（c2234fef）|116.972s|rc0|
|auto（664b9adc）|49.554s|rc0|
|emit（c2234fef）|29.846s|rc0，rust-ui，main.rs 0a1c21af544f52f07e276fcf2c9f088075cc323fc04802ee04c588d1432bb56d，锁 f9c54c2e02d4c361a3cd241ba0a50f5c0a0249ffda403c1c837d950532c178cb|
|原生编译|118.405s|rc0，fresh=false|
|finalize|116.214s|rc0|
|verify|38.354s|rc0|
|HTTP 生成器编译并运行|165.643s|rc0，-auto-notes-de322d40-back，api.at 的 65 个 api 声明，含等包缓存锁|
|HTTP 后端编译|54.763s|rc0|

source-manifest 28/28 逐行等于 Git 原始字节与镜像，整文件 330c26a2…，两组工具链的清单相同。fp_editor.at、fp_host.at、组件 pac.at 与 package.at 为 5e80224ab1cd2f92、912ecdd0cd34a56c、5e492fa4d159d4c4、00c4bf1eeca519f1，与 [FP 合同](../../specs/notes/featurepack-service-and-editor.md) 的 v0.2.1 表一致。sidebar.at 为 a07351e1700817b2c，与 NOTES-009 相同。

**候选身份。** ELF 与只读包入口同为 4b091bcb994c6aa6845d86faab1e4af755dda6a0ab818c6c2d0ab696e4d720ee，AArch64 PIE，动态依赖 libssl.so.3、libcrypto.so.3、libgcc_s.so.1、libm.so.6、libc.so.6。包清单 836eac88a908f6634a15256115dfd50fae2bdf0025879dfbeff0a35136ed2299，发行记录 fb43c252af6659a2a7d0c180d7657cc87fe57e4c08a577a6546cd98d6860fc05，spark-arm64-dev-unsigned，services 为空。P/candidate 已 a-w。独立服务 ELF 5d9a89bd2650e7fae1ea5c5e806239ac10d9d7eaad08d4f491d392123413bda9，锁 cb5d872511364d4da2c76b57081c2affeac48e2989d700997c1f4ebd51330f93。编辑器驱动 e83f2b54655ef055deea664278da1d54e982e4eda98a3b313eb6af9c2ff9b040，编译 14.884s。

### 2026-12-20 · work · T-03 · V-02/03 · AC-02/03

测试提交 ed43281，新增 tests/basic/verify_spark_roots.py 与 verify_spark_stale.py，verify_spark_notes.py 的 running() 增加可选环境。产品源未改。

- **数据根。** 同一隔离 HOME 下并排放开发默认、autoos/notes 与显式目录，各一条不同笔记。仅 XDG、显式 NOTES_DATA_DIR、启动器式注入、空 NOTES_DATA_DIR、仅 APPDATA 五种配置各只打开预期的一份，读到对应笔记，其余库 SHA-256 不变。空覆盖回落到 XDG 默认。
- **同一意图重复提交。** 服务侧同号同文重放返回 replayed，异文同号 request_conflict；编辑器侧拒写后不重输再存一次到下一修订，原用例已覆盖，本轮重跑通过。
- **两个编辑意图竞争。** 第二个 SQLite 连接持 BEGIN IMMEDIATE，服务等满 busy_timeout 返回 second_writer，无回执，库不变；释放后同一请求提交一次，重放 replayed。编辑器会话持旧稿期间由服务提交第 2 版，编辑器保存得 conflict，草稿与修订 1 保留，库仍是第 2 版；原样重试再被拒；DiscardDraft 读回服务端正文，随后编辑保存到第 3 版并在新进程读回。
- **陈旧版本。** 新请求号配旧 expected_revision 返回 revision_conflict，库不变。
- **附件。** 中文名 UTF-8 文本文件上传，重启后 list 与 raw 同原件，附件回执不改正文修订。
- **A2R 的 FeaturePack 组件不发回调。** 探针 P/fpprobe 直接读 gen0 的生成单元：对照 NavTree.SetAccent 得到 on_set_accent；FpNoteEditor 的 DraftEditInput、SubmitText、Rebase，FpWorkItemsPanel 的 Close、Create、OpenTodo、Retry，NotesWidget 的 SubmitText 之后 `__callback_events` 均为空。三个组件用空本地臂加 msg 型 prop 声明回调，rust-ui 把臂编成空操作，宿主的 on_draft_edit、on_submit_text、on_close 等不会触发。d58f3bc 修的是 ACE 的同名消息路由，对 A2R 无效。影响包内 FeaturePack 编辑区的提交与重开、工作项面板的关闭和新建。主编辑器、搜索与保存不经这些组件。交 auto-ui 与 Notes 主责，本案不改组件合同。

**冻结运行表。** 测试源码 SHA-256 前 8 位为 6ffde541、13c5ab2a、15143a17、e8f46a5b。21:43 查全机空闲，等待 0s。输入为上述服务 ELF、编辑器驱动与 P/src0。编译均在前面独立完成，用例内无构建。

|用例|结果|整命令 s|用例内 s|
|---|---|---:|---:|
|unittest test_spark_notes.EvidenceTests|6/6，0 排除|0.061|0.001|
|verify_spark_notes.py override|1/1|0.435|0.382|
|verify_spark_notes.py xdg|1/1|0.422|0.381|
|verify_spark_editor.py override|1/1|0.750|0.693|
|verify_spark_editor.py xdg|1/1|0.733|0.676|
|verify_spark_roots.py|1/1|0.566|0.522|
|verify_spark_stale.py stale|1/1|0.823|0.764|
|verify_spark_stale.py revision|1/1|0.203|0.161|
|verify_spark_stale.py lock|1/1|5.252|5.188，second_writer 等待 5.015|
|verify_spark_stale.py attachment|1/1|0.320|0.279|

整段 9.624s。新增单测 test_contending_writer_must_not_commit 核 verify_refused 拒绝 ok、错码、replayed 与带回执四种变异。首轮 attachment 因断言未过滤对照快照里的附件回执而误拒（0.354s），修正后通过；属测试错误，产品行为未变。12 份 inbox.db 分布在各用例的隔离目录。

**AV 合并后端的无窗口复核。** 仓外探针 P/av（notes-av-probe，SHA-256 395c2667c110408f0605385f4cc55ef9d7ed6f54dfeca864f2e792f9f559ad3c）调 prepare_merged_backend 与 register_checked_rust_backend，再 open_checked_file_session，base_url 端口为 0，请求不经 TCP。探针需沿用 auto-ui 工作区对 iced_widget 与 iced_wgpu 的本地 patch，否则 auto-ui-runtime 在 ace-bridge 下报 3 个错误。首次编译 119.846s 失败，补 patch 后 58.760s，修正后 40.780s。锁 d1a0a651eab0e5e2a464d14a1b8adb3d0a4863ebcb8f7831ba5e8ea7680eabe5，相对 UI 锁只多 iced_wgpu 0.14.0 与 iced_widget 0.14.2 两个条目。两代各重新制备后端，约 107s 一代，属构建成本，不是用例耗时。

|模式|第 1 代|第 2 代|合计|
|---|---:|---:|---:|
|显式目录|107.888s|109.004s|216.894s|
|XDG 默认|107.061s|107.049s|214.112s|

第 1 代核 status 的 data_dir、建 A 为第 1 版、只读目录下提交 B 被拒、恢复后同一请求提交为第 2 版、重放 replayed、同号异文 request_conflict、新请求号提交 C 为第 3 版。第 2 代新进程读回第 3 版并搜索溪流命中，库与第 1 代结束时逐行相同，只有一个 inbox.db。合并路径的拒写码是 second_writer，独立 HTTP 是 storage_unwritable。这里没有编辑器层，未核草稿状态，也未核 d58f3bc 在 ACE 上的草稿投递。

**缺宿主与无显示的拒绝。** 无显示、单独 HOME 与 XDG_RUNTIME_DIR（0700），对只读包请求 independent 入口：创建事件循环时因无 WAYLAND_DISPLAY、WAYLAND_SOCKET 或 X11 显示退出，rc1，38.667s。请求 rq 入口而端点不存在：connect ENOENT，rc1，43.328s。两次都只在默认 data/auto-notes/data 建了空库，无残留进程或 socket。运行目录为 775 时另被 XDG_RUNTIME_DIR 权限检查拒绝，socket 路径过长时被拒绝，均为我的环境设置所致。

**真窗四格。** 用户随后确认可以开窗（22:20 前后）。现场为 X11 :1、3840×2560、seat0 会话 9776 活动未锁、IBus 1.5.29。机器没有 xdotool、python-xlib 与 Pillow，在 P/live 建私有环境，自写 x11.py、launch.py 与 cell.py：按 _NET_WM_PID 和进程树认领窗口，每次输入前核登录会话、活动窗口与焦点，截客户区，XTest 送键。首次试启发现窗口归属判断有竞态并留下一个孤儿 autonix-notes，均已修正，孤儿进程按 exe 路径确认是本案后终止，未动其他进程。

22:26 至 23:25 六次轮询共约 59 分钟，EXPLORER-009 的 autonix-explorer 真窗与封装持续占用窗口，23:15 起同时挂着四个窗口，LAUNCHER-005 的 verify_spark_launcher.py 也在跑真窗，期间没有连续 45 秒的空档。XTest 输入跟随焦点，此时插入会破坏对方结果，本案没有输入或截图任何他人窗口。四格仍未执行，窗口坐标也尚未取得。23:31 起对方改为每分钟一波的短时开窗，间隙只有几十秒。三次间隙试启 a2r-independent 均在输入前结束，只取布局，不计结果。窗口 2560×1600 由窗口管理器放在 (232,238)，右侧与底部出屏；请求缩到 1900×1300 后客户区完整。空库主区是 Create your first note，左栏有搜索框与 Settings、Theme，底栏有 FeaturePack。translate_coords 给出的原点与屏幕不符，改用 xwininfo 的绝对坐标。第三次试启时焦点被对方新窗夺走，输入前的守卫按预期拒绝，没有送出任何按键。三次的进程都已收掉。窗口工具还有两处待修：按颜色定位按钮的框过宽，需限定搜索区域；坐标写死前需在编辑器视图再截一次图。四格仍未执行。

用户未就窗口协调作答。终止其他会话的进程需要用户授权，本案不做。

**00:02 至 00:09 的间隙试跑。** 修完窗口工具：按钮颜色为 (147,148,245)，窗口原点改取 xwininfo 的绝对坐标，XTest 调用、焦点比较与键符号均已改正。在 1900×1300 的客户区取得布局：New note (1780,56)、标题 (1000,208)、正文 (1200,600)、保存位置 (1520,208)、搜索框 (320,172)，写入 P/live/layout.json。驱动改为点击后核库、必要时重点。一次把库文件路径当目录传给 snapshot 导致误判，点击四次建了四条空笔记，属驱动错误，已改正。

一次试跑到标题输入：输入 zhongwen 后客户区截图里标题框显示「中|文」的预编辑，截图在 P/live/a2r-independent/shots/g1-title-preedit.png。驱动随后因键符号写法中止，该次不计结果。00:08 再次开跑，窗口出现后活动窗口与焦点即转到 ZCode 主窗（109051908），守卫在第一次输入前拒绝。这是桌面上的真实活动，本案随即收掉自己的窗口，未送出按键。

**00:16 至 00:20 两格通过。** 窗口空档后以同一驱动连续跑完 a2r-independent 与 a2r-rq。每次输入前核会话 9776 活动、活动窗口与焦点均为本案窗口。客户区缩到 1900×1300。Save 按钮的位置随状态文字变化，改为每次按颜色定位。拒写只撤掉本格私有目录与库的写权限，finally 恢复。

|格|数据目录|第 1 代 / 第 2 代就绪|合计|客户 PID|窗主 PID|XID|拒写、重开图|
|---|---|---:|---:|---|---|---|---|
|A2R 独立窗|显式 HOME/笔记|39.665 / 41.403s|135.135s|3076062 → 3084810|同客户|0x6000004 两次|见 P/live/a2r-independent|
|A2R RQ|XDG 默认|39.976 / 41.666s|135.988s|客户端另起|3085840 → 3088722|0x6000004 两次|见 P/live/a2r-rq|

两格业务序列相同。New note 空白建为 n-1 第 1 版，回执 ui-new-1。标题输入 zhongwen 后 Escape 取消，再输入并空格提交「中文」，截图可见预编辑与取消后的结果。正文 qingshan 提交「青山」，Save 到第 2 版。lvshui 组成「青山绿水」后拒写并点 Save，画面显示 Unsaved changes、Save failed. Retry or discard. 与 Discard，草稿完整，库仍是第 2 版与原两份回执。恢复权限后只点一次 Save，第 3 版，回执 ui-upd-3。回车后 xiliu 得「青山绿水」加换行加「溪流」，第 4 版，回执 ui-edit-4。关窗后新 PID 打开同一目录，两行正文同前，搜「溪流」命中，追加 9 显示 No matching notes，退格恢复，库未变。RQ 的 X 窗属宿主进程，末窗关闭时宿主记「末窗关闭——daemon 退出」，两代宿主与客户端均返回 0。四代退出后无子进程、无窗口，/proc/net/unix 无本案端点。

**AV 两格。** 00:22 与 00:26 两次启动 av-independent，合并后端装配完成、窗口出现，但活动窗口与焦点转到非本案窗口，守卫在第一次输入前拒绝。00:33 第三次跑完：av-independent 两代合计 225.294s，第 1 代就绪 88.837s（含合并后端装配），客户 PID 3141487，XID 0x6000004，两代均返回 0，无子进程与窗口残留。数据目录为显式 HOME/笔记，库断言与 A2R 独立窗逐项相同：第 2 版「青山」、拒写不变、重试第 3 版、两行第 4 版、重开同文、搜索命中、无结果、恢复。客户区截图显示 Save failed. Retry or discard. 与 Discard、重试后的 Saved、两行正文和 No matching notes，见 P/live/av-independent/shots。AV 顶栏另有主题、Quick card、Notes widget、行动项，本轮未点。

av-rq 未完成。00:42 至 01:05 六次尝试：一次在第一次输入前被夺焦，一次到 5 张截图后被夺焦，其余因 LAUNCHER-005 与 EXPLORER-009 持续开窗没有 20 秒以上的空档。每次驱动都在输入前停止并收掉宿主与客户端，宿主日志有「末窗关闭——daemon 退出」。01:19 再试一次到 5 张截图后被夺焦，当时 LAUNCHER-005 与 EXPLORER-009 仍在开窗。

01:23 用户再次让出空档后跑完：av-rq 两代合计 231.634s，第 1 代就绪 94.711s（含合并后端装配）、用时 41.022s，第 2 代就绪 82.310s、用时 13.413s。X 窗属宿主进程 3340753 → 3364970，XID 0x6000004，数据目录为 XDG 默认 data/auto-notes/data。库断言与其余三格逐项相同，客户区截图显示 Save failed. Retry or discard.、Discard、重试后的 Saved、两行正文和 No matching notes。两代宿主与客户端均返回 0，无子进程、窗口和本案端点残留。

**Spark 真窗四格 4/4。** 均为 X11、wgpu、IBus 拼音，窗口缩到 1900×1300，只操作本案窗口。未验双窗隔离、Quick card 附件、主题整窗换色、剪贴板、拖放与文件对话框。

**未执行。** 错包拒绝沿用 NOTES-009 的结果，未重跑。

**过程失误。** 一次手工调试合并后端时未隔离 HOME，也未设 NOTES_DATA_DIR，会话落到真实 ~/.local/share/auto-notes/data。数据目录的 status 断言在任何写入之前失败。核对创建时间：~/.local/share/auto-notes 及 inbox.db 生于 22:02:34，与该次运行的就绪时刻一致，此前不存在；库内 notes 0、requests 0。确认是本次新建的空目录后已删除，未覆盖或读到任何既有资料。之后所有运行都经 P/av_run.py 使用隔离 HOME。

### 2026-12-20 · work · T-04 · 阻断

安装态四格与端点回收需要 D04 交来的同版安装机。当前 Aunix 来宾没有 ui-desktop、Notes 包或 autoos 包根，OS-106 尚未开工。`ui-desktop --launch-installed` 只验 x86_64 ELF，Spark 的 ARM64 开发包不能替代。V-04 的 0/4 保持待验，AC-03 只有 T-03 的拒写恢复部分。

**本机可做的回收部分。** run1、run2 全部结束后复查：无 auto-notes-de322d40-back、spark-editor-test、fp-probe 或 autonix-notes 进程；两轮日志里的 38 个回环端口无一仍在 LISTEN；同 UID 可读进程的 fd 中无指向本案运行目录或 inbox.db 的句柄；无本案的 unix socket 监听。Todo 服务缺席时 `/api/fp/todo/query` 返回 service_unreachable，主路径读写照常。这证明独立服务与无窗口驱动的退出，不替代安装态关窗后的端口、宿主和 RQ 端点回收。

### 交接 OS-106 · D04

|项|内容|
|---|---|
|产品源|71c4b26 的 src（树 afcf38d5）、pac.at、vendor/stylekit、vendor/themes，Todo 组件 6333ada0。比 OS 现 pin 78d2b4a 多 sidebar.at 与 fp_editor.at 两项修复，采用前需更新 gitlink|
|打包输入|source-manifest 28 行，摘要 330c26a2…。Spark ARM64 参考包 ELF 4b091bcb…、清单 836eac88…，仅作对照，x86-64 须在 Aunix 重编|
|工具链|auto-ui a084f296 不能编译本产品；c2234fef 可用。D04 采用任一版本前先编译 Notes|
|服务|A2R 包 services 为空，保存不要求独立服务。015-notes HTTP 服务仅供 FP 宿主与资产上传，默认 17819；Todo 不可用时主路径照常并报 service_unreachable|
|数据根|启动器对 notes 注入 NOTES_DATA_DIR=$XDG_DATA_HOME/autoos/notes，库为 autoos/notes/inbox.db；非空用户覆盖优先。历史 auto-notes/data 不会被读取|
|运行库|libssl.so.3、libcrypto.so.3、libgcc_s.so.1、libm.so.6、libc.so.6|

交接只在本仓记录，未改其他仓。

### 2026-12-21 · stage: new · PLAN-010 · revision: 2 · outcome: pass（仅分工修订） · next: work（T-04）

用户确认两台主机、四种系统与架构组合。原计划 r1 文本 SHA-256 为 `5aefc380b3535f795697d8974496902e1783a0b958692761a792386bb4fb39b6`。本次仅修订计划，未新增验证通过项。此前排期和等待条件保留作历史，当前按 §§4、6～8 及 [分平台交接表](../../../../auto-lang/docs/design/strategy/v06-m3-m35-execution.md#handoff) 执行。

T-01～03 保留。T-04 核最新两格 A2R 证据与待补 AV，分列中文、附件和拒写等业务结果。保留抢焦中止、工具 a084f296 与 c2234fef 差异，在采用版复核。

采用版本、工具或场景变化时，原证据仅供对照，补验受影响项。本次修订不扩大执行、发布或环境操作授权。

### 2026-12-21 · stage: work · PLAN-010 r2 · T-04 · outcome: **pass（Spark 4/6，转 T-05 独立复审）**

- **基线与源码树**：`auto-notes` `main` `56d8e67df254ae509e2e7868c89096feb0770ff6`（`HEAD:src` = `afcf38d5ba12cb66ff76d4efc0b9b97ce2eac6e2`，与 `71c4b26` 同源，仅增计划与真窗记录；OS `apps/auto-notes` gitlink 仍为 `78d2b4a`）。
- **四格真窗复核（`P/live/*/events-*.json`）**：四格均 `"rq_listeners": []`、`"mine_left": []`、`"login": ["9776", "active"]`；`a2r-independent` `135.135s`、`a2r-rq` `135.988s`、`av-independent` `225.294s`、`av-rq` `231.634s`。中文预编辑/取消/提交、拒写保留草稿与 revision 2、恢复后单次重试升版、重开与搜索均已实测通过。
- **V-04 冻结脚本重放（`P/r2-verify-*`，预建产物，零编译）**：候选 ELF `4b091bcb…`、manifest `836eac88…`、release `fb43c252…`、服务 ELF `5d9a89bd…`、编辑器驱动 `e83f2b54…` 摘要均复核一致。
  - `python3 -B -m unittest discover -s tests/basic -p test_spark_notes.py -v`：**6/6 OK**（`0.002s`）
  - `verify_spark_notes.py override`：`rc=0`（`0.459s`）；`xdg`：`rc=0`（`0.454s`）
  - `verify_spark_roots.py`：`rc=0`（`0.532s`）
  - `verify_spark_editor.py override`：`rc=0`（`0.774s`）；`xdg`：`rc=0`（`0.762s`）
  - `verify_spark_stale.py`：`stale` `rc=0`（`0.856s`）、`revision` `rc=0`（`0.222s`）、`lock` `rc=0`（`5.232s`）、`attachment` `rc=0`（`0.354s`）
  - 回收检查：零残留 Notes 进程、零监听 `17819` 端口、零残留 unix socket。
- **`auto-ui` 工具链差异核查（`a084f296..d613af87`）**：`git diff` 证明 `crates/auto-ui-tools/src/rust_ui.rs` 零变动；`crates/auto-ui-compiler/src/ui_gen/rust.rs` 仅含 `dacbe4d7`（`json!` 动态字段修复），未改动 `&String == String`（E0277）/ `tg.as_str()`（E0599）发射路径。本案 Spark 候选继续绑定已验 `auto-ui@c2234fef` 工具链，不越界修改 `auto-ui`。
- **交接边界**：`C03-A` 安装态四格与 `OS-106 D04` 交 Aunix x86-64 / `OS-107` 接收；`S5b-K` 交 `OS-105`。未验项保持诚实列明：A2R FeaturePack 组件回调（空本地臂 `msg` prop 限制）、双窗隔离、Quick card 附件真窗交互、主题整窗换色、剪贴板/拖放/文件对话框。

### 2026-12-21 · stage: review · PLAN-010 r2 · T-05 · outcome: **pass（5/6，转 T-06 归档与清理）**

- 独立只读复审子代理（`db639758-924c-4fa8-9fcf-aede2da70828`）复核 `reviewed_commit: 37394c020c368f23ad09fe818fb7a64c3a0ca7ac`，**0 项阻断发现**，详情见 [docs/reviews/plan-010.md](../../reviews/plan-010.md)。
- 非阻断精述注记：报告中将如实说明独立窗截得 `g1-title-preedit.png` 内联预编辑但 `cancelled` 同帧未重绘、RQ 截得空白预编辑帧（四格功能性 Escape 取消均已由实库标题 `中文` 证实）。`SD-01` 确认无需修改 `standalone-runtime.md`。

### 2026-12-21 · stage: merge · PLAN-010 r2 · T-06 · outcome: **archived（Spark 6/6）**

- 正式报告：[docs/reports/plan-010.md](../../reports/plan-010.md)（含精确截图精述注记、`OS-106 D04` 与 `C03-A` 交接清单）；复审：[docs/reviews/plan-010.md](../../reviews/plan-010.md)。
- 已归档至 `docs/plans/archived/010-m3-notes-installed-recovery.md` 并调整相对链接；`SD-01` 确认无需修改 `standalone-runtime.md`。
- 材料清理：核零无关进程与零仓内软链（仅 `live/venv/` 4 条 venv 软链）后，已删除 `plan-artifacts/plan-010/auto-notes`（`174,268` 文件，`74.69 GB`，`5.61s`）并更新 `.retention/policy.json`（`status: deleted`）。

## 10. 待澄清事项

由 Notes 和 OS 负责人按实际采用提交决定需重验的功能。缺真实输入法或资源服务时保留对应项。
