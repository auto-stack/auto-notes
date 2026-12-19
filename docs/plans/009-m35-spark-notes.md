---
plan_id: NOTES-009
status: executing
feature_name: M3.5 S2e Spark 原生 Notes 中文编辑、拒写恢复和重启
author: [Codex]
created_at: 2026-12-20
updated_at: 2026-12-20
plan_revision: 1
current_step: 1
total_steps: 7
base_branch: main
base_commit: 70cc02828ca74af1d766de7926e2365cb973ef29
depends_on: [NOTES-007, NOTES-008, UI-277, PLAN-1384]
supersedes_spec_components: []
new_spec_components: []
touched_goals: []
---

# NOTES-009 · Spark 原生 Notes

## 0. 变更摘要

用户已分派本会话持续实施 M3.5 S2e 到本地收尾。唯一主办仓为 auto-notes。真实应用和本机 ARM64 组合属于本案。按 auto-os/AGENTS.md §1、§2.1 在独立 clone 的 main 顺序工作。禁止推送、发布、改 gitlink、接入其他会话的树或材料。方案呈现给用户，另核图形时段。未实测项保持待验。

## 1. 目标

复现同一笔记的中文保存、拒写时保旧保稿、重试、关闭、重开读回及目录身份。核输入法、主题、附件和服务。交 S5b、W3a/b 分端复验。

## 2. 架构方案

复用 UI-277 归属检查与 UI-276 的真实多单元应用制备。用独立测试目录和真实产品后端逐层验证。只在本仓引入可重放的专用测试、指南和经复现必要的产品修正。框架缺口先定位并交主责，若改框架另按其规约取号建专树。

## 3. 技术栈

Spark Linux AArch64 GNU、Xorg、受检 AV、受检 A2R、Iced、独立 RQHost、Rust dev、Python 3、SQLite。登记 P=/home/zpm/autostack/plan-artifacts/plan-009/auto-notes，构建缓存、启动状态、输入镜像和证据均在 P。

## 4. 需求分析与背景调查

- 兄弟仓 auto-lang/docs/design/strategy/v06-m35-delivery-roadmap.md §2 S2e、design/83-spark-native-linux-and-arm64.md S2、roadmap-v0.6.md M3.5、v06-m3-wave3.md §3、C03。1384 的文件重开及 1329 的装配只证基础能力。1404、1405 在途代码隔离。
- auto-ui/docs/plans/archive/277-m35-spark-counter-four-modes.md §9 和 docs/guides/spark-counter-matrix.md 给出 AV/A2R × independent/rq 的启动与所有权。276-m35-spark-notes-a2r-package-and-os-launch.md 实测的是 x64 Wayland 首帧与初始化。不能替代本案编辑和数据。
- auto-os/docs/plans/archive/101-m35-linux-product-inventory.md、docs/reports/m35-linux-product-inventory.md、docs/specs/release/m3-release-app-scope.md、docs/plans/100-m35-aunix-desktop-release-adoption.md §9。OS 固定 78d2b4a、产品 main 70cc028 均指向 d481fac5b1516e1d42c85d2d950f772d06676844。pac.at 1.0.0，daemon 015-notes，应用 notes，Todo 固定 6333ada。OS 组合只读。OS-100、103、Windows 不是前置。
- 本仓 docs/specs/notes/{standalone-runtime,durable-inbox,quick-card-assets,work-items-panel}.md、docs/specs/theme-adoption.md 和 src/front/{app,editor,notes_store}.at。SaveDraft 调 update_note_r，发布后读 revision。独立 notes-service 是 FeaturePack HTTP 路径，不能假定应用保存必经 TCP。

## 5. 详细设计

1. 从 Git 原始字节备齐 src、pac、vendor/stylekit、vendor/themes 与同级 auto-todo 的 workitemsfp，核依赖和锁。禁止换示例、删导入或改默认用户目录。明确 Vue 专用依赖的适用性。工具和生成工程独立缓存，先查全机占用再串行重任务。
2. 追合并调用到 src/back/api.at、repository.at、inbox.db。显式 NOTES_DATA_DIR 与去掉 APPDATA、NOTES_DATA_DIR 后的 XDG_DATA_HOME/auto-notes/data 分验。区分 OS 注入 autoos/notes。独立服务只用本案回环端口，核进程、绑定、真实写读与重启。Todo 不可用时核提示与主路径。
3. 主编辑区输入中文 A，明确保存。输入 B 后用独立写锁或真实权限拒写，看终态错误、可见草稿、同 ID 原正文与 revision。解除后原意图原稿保存一次，核回执和新修订。再改 C，核不同意图。关窗和重开复核原目录、正文、搜索及无重复记录。每格单独验，不用初始化、模拟、日志或首帧代替。输入法预编辑、取消、提交、焦点隔离及剪贴板按真通道分列。只操作自有窗口，锁屏、焦点丢失、用户活动即停。验附件合成字节上传回读与坏件，记录媒体设备可见性与实际覆盖。
4. 记录 PID、XID、事件归属、RQ 代次、动态库、端点和终态。缺宿主、错包、失败重放、残留检查均按真实入口。合成负控只测判据。

### 规范增量

当前只验证现有合同，无拟议公共接口变更。若实测需改合同，先按 SD 编号修订并界定影响。通过后在本仓沉淀运行方法与确证范围，路线状态和跨平台回执按来源交接，不替其他目标签收。

## 6. 测试设计

以下 work 首轮均未执行。每项记录输入、退出、耗时、首次失败与重放、发现和执行数量。review 独立核实。merge 核冻结身份和实际收尾。

|检查|实际入口与判据|
|---|---|
|V-01|git rev-parse、git ls-tree、sha256sum、readelf；cargo build --offline --locked，AutoMan、auto-ui-tool 和 emit-aunix-a2r-app。错目标、错件或缺宿主须拒绝。|
|V-02|新增 tests/basic/verify_spark_notes.py，服务或真实合并入口 + 独立只读 SQLite。正文、修订、请求、落点、拒写恢复、重启和附件逐步断言。负控错目录、假成功、丢稿、重复重试。|
|V-03|auto run -r av --av-window independent 或 rq，emit-aunix-a2r-app emit/finalize/verify/launch-dev --package-target spark-arm64-dev 两模式，RQ 先启 auto-ui-tool rqhost --pipe。逐格执行 §5，目读客户区和核数据，不用无头结果折抵。|
|V-04|python3 -B -m unittest discover -s tests/basic -p test_spark_notes.py，核测试拒错、文档、进程与材料清单。|

## 7. 验收标准

- AC-01 work · V-01 产品身份、主题、依赖、服务实际拓扑、真实 ARM64 工具和候选可复核。
- AC-02 work · V-02 显式与默认目录、写拒绝和恢复、真实读写重启及媒体基础项有独立证据。
- AC-03 work · V-03 四格真实编辑、保旧保稿、再存重开、输入、资源和回收按 §5 逐项签收。任何缺口具名保留。
- AC-04 work/review · V-04 反控有效、测试与复测可重放、S5b 和 W3 目标分列，review 独立核 AC-01～04。
- AC-05 merge · 冻结复核、按本仓 archived 路径归档、登记和材料清理对账完成。

## 8. 执行步骤

- [x] T-01 work · /home/zpm/autostack/auto-notes main。登记 P，核 pac、依赖和真实调用，V-01，AC-01。
- [ ] T-02 work · 接 T-01，制备双轨、核真服务与错件拒绝，V-01～02，AC-01。
- [ ] T-03 work · 接 T-01～02，新建 tests/basic 专项，核数据、失败、重试、附件与反控，V-02/04，AC-02。
- [ ] T-04 work · 接 T-02～03，获准空档逐格真窗、输入与退出，V-03，AC-03。
- [ ] T-05 work · 接 T-01～04，指南、冻结验证和三方交接，V-04，AC-04。
- [ ] T-06 review · 接 T-05，独立复核、遗漏和健康检查，AC-01～04。
- [ ] T-07 merge · 接 T-06，沉淀、归档、清理和核对，AC-05。

## 9. 复审记录

2026-12-20 · stage: new · NOTES-009 r1 · outcome: pass · next: work。按用户分派的 S2e §0～8 推进，其他目标另验。无既有活动计划或本仓分配脚本，查重后按 .next-id 分配。

### 2026-12-20 · stage: work · r1 · T-01

本机 /home/zpm/autostack/auto-notes，main，独立 origin=https://github.com/auto-stack/auto-notes.git，单 worktree，无 alternates。原先缺 clone，按 §2.1 建立。用户已分派实施，计划基线 0902cc7，用户另明确“先做独立项，等我通知再开窗”。至此未操作 X11。P 按 §3 登记在 plan-artifacts/.retention/policy.json，为 owner NOTES-009 / Codex Spark 在途。以下相对材料路径均位于 P。开发构建使用 rustc 1.100.1 (20ddd0171) aarch64-unknown-linux-gnu，dev、-j5。无编译 L 案或 UI 案代码修改，不跑 auto-lang 固定组。

- Git archive 镜像仅用已提交输入。产品 70cc028 与 OS detached 78d2b4a 的根树见 §4，git diff 为空，私有镜像 S=P/src。Todo 取 OS 组合 pin 6333ada05566ac695027a28d76051090da1025e6 的只读 Git 字节。auto-ui c2234fef024b16a32e615615f80cc63ced8b63bc（相对 UI-277 的 7dafbb88，crates、Cargo.toml、锁零差），auto-man 664b9adc64e0fd4661a1d76222cf9c3a53658d07、auto-down 48cd962fbd4ada8bdc9411ceaf1e5cdd125aace9、auto-web 10db13179af1f1cf35ba9f5ca7d05bd9e37082f0。
- 首次 auto-lang 121e9d7a39197f84aea0b56645596b6bbb936cc7 锁拒绝 rc101，0.186s。仅在 P 以离线 metadata 发现 UI 锁的 native 新增 rustix 1.1.6。改用已验 277 语言依赖 6fa63e219dfdfcbc88a9a9011cb82c95f01eddeb 并恢复原锁，原镜像保留为 first-lang。未更改语言仓或主锁。UI 锁 af65e4d8f71a549c0afe112db88eb345ac0b3ea06702ff13a69a6b58ccec5f14，Man 4bc373caa1cb443e25037e56f5954d307a4cfa6b227c32ccd8e0656747d36d16。
- themes 0.2.0 的 pac、theme-package.json、themes.at 与 UI packages/themes 对应文件同字节，themes.at 329c2d56d208。应用导入 Auto，默认暗色，跟随宿主，accent indigo。vendor/auto-down pin c39ac7f9 属 Vue npm 依赖，原生构建无 npm。workitemsfp 组件及 stylekit 已实际入源清单。
- AV 公开包入口 run_vm.rs prepare_checked_back_topology_for_plan → auto_web::api_gen::prepare_merged_backend → 注册 Rust cdylib → native_proxy checked file session。A2R 多单元发射主程序内含 __auto_wait_update_note_r → api_impl → db → repository，无外部服务要求。独立 015-notes daemon 是另一个入口，manifest 默认 17819，NOTES CLI 和服务测试不去抢这个端口。Todo 独立端口及合成凭据用于不可用反控。

### 2026-12-20 · work · T-02/03 部分准备

- S/auto-ui 运行 cargo build --offline --locked -p auto-ui-tools --features linux-x11 --bin auto-ui-tool --bin emit-aunix-a2r-app --target-dir P/host（109.304s），同目录 --manifest-path ../auto-man/Cargo.toml -p auto --bin auto（48.022s）。exit 0。原依赖警告含 runtime 284、tools 27 及 AutoMan 未来不兼容提示。工具 SHA256 顺序 d0fea03f7541f301c9ba2b2274b3ebacfe92118ebb1e6b801c2346457368e9da、4287ebe6db578d0cb82a608b44ab9718dd417a8bbe91a5b1dfbd2790bb369281、6b6a296974957a2b61d8c48dcbfec28f9b31dd1bd61a52c9fa0a4bf9e250e881。
- emit（29.589s）按 UI-276 §6 自动选择 rust-ui。显式 --emitter checked-a2r 对 view 报 source.unsupported，rc1，1.360s。该窄入口不能签通过。实际多单元包有独立证据要求。source-manifest 共 28/28 逐文件核验，4bbb821cc41c679f0c08d3d74c3555beb7e7e6084e30817f376b05844b17dead 与 UI-276 同。gen/src/main.rs 7a5937f56813215a4c766cc2ff1bdbfc51aa6843d2711be51b477b8338e52a41。默认 Cargo.lock 的来源/版本/校验集合仅新增 autonix-notes，dev 编译 115.586s。详见 P/emit.sh、gen、native、native.jsonl。
- HTTP 生成使用 auto_web::generate_api(project, "rust")，未启用宽松装配，非 scaffold，65 端点。临时调用器初次同时匹配两份 rlib，改取 UI 构建的 59366b38 后原生链接搜索路径过长，缩到含静态库的目录。第一次生成缺 AUTO_GENERATED_TARGET_ROOT 实存目录，建 P/back-cache 后成功 74.133s。全新离线锁遇到 serde 撤回，Web 锁遇 pin-project-lite 缓存不全，改以 UI 原锁为起点，锁定后补下载 axum 0.7.9、axum-core 0.4.5、matchit 0.7.3、tower-http 0.5.2。http/Cargo.lock cd4e7f6ba2b2cb51928643d7525a637751ef7d6ceabe20e5280fc8a2bf244ecb。生成目录 cargo build --locked --offline -p auto-notes-f752a0cf-back，dev 49.119s，实际服务器 SHA256 2374239048f56aff9395c5ed895383ffeb506872b33d63f12cdbb347f7444831。只在 P，未安装或替换 daemon。
- S2e 现场和独立检查待续。未申请路标完成，不推送。

## 10. 待澄清事项

用户确认无干扰的真窗时段后才用共享键鼠，独立项继续。超出 S2e 的框架协议或产品行为变更另交责任方决策。
