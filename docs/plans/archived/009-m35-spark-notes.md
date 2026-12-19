---
plan_id: NOTES-009
status: archived
feature_name: M3.5 S2e Spark 原生 Notes 中文编辑、拒写恢复和重启
author: [Codex]
created_at: 2026-12-20
updated_at: 2026-12-20
plan_revision: 1
current_step: 7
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
- [x] T-02 work · 接 T-01，制备双轨、核真服务与错件拒绝，V-01～02，AC-01。
- [x] T-03 work · 接 T-01～02，新建 tests/basic 专项，核数据、失败、重试、附件与反控，V-02/04，AC-02。
- [x] T-04 work · 接 T-02～03，获准空档逐格真窗、输入与退出，V-03，AC-03。
- [x] T-05 work · 接 T-01～04，指南、冻结验证和三方交接，V-04，AC-04。
- [x] T-06 review · 接 T-05，独立复核、遗漏和健康检查，AC-01～04。
- [x] T-07 merge · 接 T-06，沉淀、归档、清理和核对，AC-05。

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

### 2026-12-20 · work · T-02 · V-01

1. 开发包。Cargo JSON 中唯一 bin 是 fresh=false 的 autonix-notes，AArch64 PIE，解释器 /lib/ld-linux-aarch64.so.1。原 ELF 与只读包入口 SHA256 均为 2f1bafae3e9c2bca64a997eb800b5dd16cf94e52076c728ccddba0c4b91b9436。candidate/notes/package-manifest.json fe9f0e7499bbedf9fb5748fef1d11447d2caf7215537abffaa83162201e22dfa。外部 notes.release.json 2d87900aaa688098207fb4d037b6bd2b2fde2f4ed570c4e743ee7255c960a68e。包声明两模式、services=[]、engine=a2r。tools 的 package 验证不能推出业务运行。P/pkg.sh 在 dev 工具和 1,168,938,808 字节未剥离 ELF 上 finalize 117.084s、verify 38.560s、independent/rq dry-run 各 38.829/38.790s，均 rc0，spawned=false。x86 目标验 ARM、invalid 模式、全零外部 manifest 摘要分别命中目标/模式/摘要拒绝。整段含制备 312.355s，未拆测各负控耗时。未调用 release 编译。
2. 缺宿主实包。无显示、单独环境，以 launch-dev 对上述原件请求 rq，命中指定端点 notes9-abs connect ENOENT，退出 1，43.477s。注册原生 themes v0.2.0，digest 前缀 9fa07742dc68，2 族。XDG 默认目录 h/data/auto-notes/data 的 inbox.db 零笔记，完整性 OK。无 TCP 服务要求。
3. AV 工具。清除 DISPLAY、WAYLAND_DISPLAY、WAYLAND_SOCKET。S/auto-notes 执行 auto run -r av --av-window rq，AutoMan 3881297 → 工具 3881314 → 客户 3881322。avabs.entry 中 sibling_units + back_api，package，merged，src/front/app.at。非预制后端，装配通过 107427ms、就绪 109494ms，包含同组生成锁等待。业务端点采用进程内后端。n9-av-abs connect ENOENT 后启动器 rc1，122.802s，未出现独立窗。ha/dir 是显式 NOTES_DATA_DIR，库零笔记。r 与 ra 下均无 socket。两次只计负控，0 窗。自动选择的 rust-ui 与显式 checked-a2r 的能力差异保留给 UI/S5b，不把窄配置记绿。

### 2026-12-20 · work · T-03 · V-02/04

实现 46658d9cb8ba9b89ce302b510a3ce97be22d91a0，见[复跑指南](../../guides/spark-notes.md)。产品 .at、默认端口和协议未改。以下均为合成单笔记。A=初稿：青山。B=第二稿：青山与绿水。C=第三稿：树影・溪流 '甲' 加 LF 与“重开后读回。”。自动化下生成编辑器和 HTTP 创建动作不同，各自独立断言修订。均用非 root，去除本人新建的 DB 和父目录写权限，finally 恢复，无全局停进程。独立读取 SQLite，核 quick_check、notes、requests 的 request_id、note_id、kind、rev、doc_json 和唯一数据库。

- HTTP。服务以 A 创建为修订 1，Todo 仅用占用但未监听的回环地址，合成凭据，query 得 service_unreachable，主路径仍正常。预先发 ui-edit-1，B 返回 storage_unwritable，无成功回执，旧行与历史不变。恢复后以原请求重试得修订 2，完全重放得 replayed，异文同号返回 request_conflict。ui-edit-2 提交 C 得 3。重启服务后以 ID 和搜索溪流分别读回。独立 multipart 上传中文名图片，拒绝 bad/name，跨代 list、asset_attach 回执与 raw 原字节相同。首测 s1 0.469s 因把独立附件回执算作正文提交而误拒，分别核两类后 s2/s3 0.457/0.451s 通过。额外 P/lock.py 用第二个 SQLite 连接真实 BEGIN IMMEDIATE，5.008587s 后 second_writer，旧行与回执不变。ROLLBACK 后同请求重试、重放、重启验证单次更新，整项 5.253s，rc0。
- 合并服务。以同版 auto_web::api_gen::prepare_merged_backend 生成并经 auto_ui_runtime::native_proxy 注册。HTTP 与 merged 工作区独立。初次沿用 HTTP 锁因新增直接 tower 依赖触发装配变化拒绝，77.397s，未进入请求。核对 lock 差异只有此项，保留新锁 7c57f1fdf79401af775cd66b2b6a843f14b2eb3c4f383f1029abefe437d67913 重放，workspace_lock 从 519eb077 变 106b5b6。两代 verified cdylib SHA256 bc3703bf220ae6f0ad4e42c46a29d6d23402993a38c27d83a1784107e28ab02f。P/merged_check.py 接 P/prepare.rs，独立进程 3850375 → 3855601 分别注册到同 API 并 open_checked_file_session，核 base_url 端口为 0。native_json_for_tests 发真实 GET/POST/PUT，健康、显式目录、Todo、输入 A/B/C、拒写、重试、重复、冲突、重启搜索和磁盘同 HTTP 判据，附件另走 HTTP。准备 75.665499/149.893684s（第二代含等待生成锁约 75s），请求 0.131813/0.004379s，总 225.765s，rc0。
- 受检 AV 编辑事件。P/av.rs 用同一注册入口、NodeDesktopBridge::load_app 原样源、open、ScriptStep::AwaitAction、step 到 script_settled、evidence、close_session。P/av_check.py 实测 3854753，首次 OBS 108.426093s，动作至 112.272914s，含退出 112.394s。NewNote 空行 1，EditTitle、EditBody A、SaveDraft 后 2。EditBody B 后拒写，失败的 SaveDraft 终态 Ok，package_states 的 st_dirty=true、st_conflict=true、st_draft_body=B、st_draft_revision=2，frames[0].labels 有 Save failed. Retry or discard.，库仍 A 及原 2 份回执。解除后不重输直接 SaveDraft，B 修订 3，Saved。再编 C 到 4。发号受阻时没有挪用旧 ID，此轮回执依次 ui-new-1、ui-edit-2、ui-upd-3、ui-edit-4。P/av_reopen.py 新进程 3878633，初始 103.194052s，SearchChanged 后 104.310555s，总 104.434s，仍同一隔离目录 av1/isolated、同一 n-1、完整 C、4 份回执，st_search=溪流。av_observe.py 复核状态、标签、错误与终态 9/9，删除事件、错误终态、错正文、错修订、丢 dirty、删失败标签六份变异全部拒绝，共 0.057s。以上为 CPU 包会话，未观察窗口或 IME。
- 生成编辑器。先在 P/probe 对同源 Rust 试接，19.858s 制备、0.208s 运行。持久测试入口 tests/basic/spark_editor.rs 仅在测试中 include 原 gen/src/main.rs，初始化 EditorPanel，经 dispatch_named 走 EditBody 和 SaveDraft。编译 20.727s，bin 为 spark-editor-test，fresh=false，31a7d268ea86e5214fe25402a34e1e49bef53f1aa7c2ad4ab10666ad88bf97c7。A 到 2，失败时 B、dirty、conflict 同 AV，解除后重试 3，再编 4，新进程先直接读回再 SetSearch。XDG 与显式目录各跑两代。e5、e6 初跑 0.688/0.722s，给观察管道增加三秒读超时后下表复验。已有生成源码及上游警告保留，Cargo JSON 警告 primary span 未指向新增 driver。
- 媒体和输入基础。主题包、Noto Sans CJK SC、IBus libpinyin.xml、/dev/dri/renderD128 及 /dev/snd 节点可见。仅做 GStreamer 1.24.2 无窗口验证，pngdec/videoconvert/audioconvert/fakesink 均可发现。静音三缓冲过 audioconvert → fakesink，0.010s。有效与截断 PNG 到 fakesink 都 rc0，无法区分，改查 RGBA 实际输出分别 ff0000ff 一帧、0 字节无帧，0.014/0.012s。没有声称应用内已显示图片、实际音频输出或硬件加速。

#### 最终独立项运行表

P/final.sh f1 仅顺序调用指南命令与 rustfmt，已核测试源码与上述提交相同。总 2.462s，9/9，跳过 0。编译在前面独立准备，非用例内构建。发现与清理未单测的部分包含在整命令时间。受检启动和实包制备按既有开发入口另计，未计为新增日常快速用例。

|模块/命令|发现、执行和排除|执行含清理 s|整命令 s|
|---|---|---:|---:|
|test_spark_notes.EvidenceTests|发现 0.037501s，5/5，0|0.000634|0.082|
|verify_spark_notes.py override|直启 1/1，0，端口 47003 → 60705|0.431248|0.491|
|verify_spark_notes.py xdg|直启 1/1，0，端口 53757 → 37389|0.409039|0.458|
|verify_spark_editor.py override|直启 1/1，0，3892511 → 3892522|0.657881|0.708|
|verify_spark_editor.py xdg|直启 1/1，0，3892692 → 3892693|0.654948|0.707|
|rustfmt --edition 2021 --check tests/basic/spark_editor.rs|格式检查通过|未拆|0.015|

五例均为 Python 3.12，前缀 test_spark_notes.EvidenceTests。test_failed_write_must_be_terminal 0.000163s，test_refusal_must_preserve_draft 0.000071s，test_stale_or_duplicate_success 0.000052s，test_wrong_directory 0.000034s，test_wrong_durable_state 0.000218s。四个 CLI 含 setup、检查与退出均 <10s，HTTP 自有进程由测试发 TERM，wait 后 -15 且监听消失，编辑器 EOF 正常退出。权限恢复与错误路径纳入检查。

错峰。真实执行前查全机 ps、pgrep，避让 1404 的 spark_runtime_1404、spark_elf_1391、nextest archive/run、auto-lang 构建与 1405 的 callback_bridge、linux_async 等。首轮 56+18s 等空档。多次独立准备还遇 56s 重查，成功轮轮询读数见 P/wait，含本案内串行及重叠等待，不能相加作墙钟。f1 前单独等 2s。未终止其他进程。原生开发构建和被测程序仅用 P，guide 下为复跑工作区。Cargo 全局缓存仅解析和补依赖，不做跨案清理。

#### 复跑与资源

按指南独立制备 HTTP 生成器和新工作区 P/guide。沿用本案 S 和 host Cargo 缓存，在子目录创建仓外调用器与独立 back-cache，编译生成器 1m13s，制备与重建整段 235.720s，含最后 dev 编译 58.56s。diff -qr 对照 10 个服务源文件一致，Cargo.lock 同上。AArch64 开发 ELF 04988d652860e90d2e1fb3b082b1da0987cd62d2c912860c452546117ebc3c2e。按 readelf -WS 的偏移/长度逐节核算，差异仅见 .note.gnu.build-id、.symtab、.debug_info、.debug_str，.text 同为 4c0e185ee2343bbb2e09509c20433c7160b69d2d0df367ae95ebf59ca9f76ff0。

复跑测试前遇 1404 及其他 ACE 验证，轮询 56s 后重查，再等约 4s。以第二件独立启动 guide-x 和 guide-o，XDG 43607 → 54897（0.418639s，整命令 0.504s）、覆盖 49511 → 56787（0.410489s，整命令 0.472s），两项全过。直接 unittest discover 5/5，执行 0.001s、命令 0.082s。全部体检复核文档链接、五段 Bash 语法、三份 Python AST、driver 与编译输入同字节、记录 PID、两个专用 UDS、输入树无链接，0.165854s。另查可读同 UID 进程 cwd、exe、fd 和 maps 无 P 引用，0.105s，未查其他 UID 或不可读进程。组合 pin 和检出仍为 78d2b4a，git diff 70cc028 -- src pac.at vendor 为空。

材料对账。P 内 src 和 first-lang 镜像、host/native/back-cache、guide、gen、http/merged、probe/editor、candidate、各轮数据目录和本案日志/探针约 35 GiB，状态 executing，保留给真窗复核。归档前按登记逐项确认，收尾才删。没有外部发布目录、额外安装件或 Git 工作树。新验证入口与指南是产品回归材料，原始证据未暂存至 Git。

### 2026-12-20 · work · T-04 等待现场，T-05 预交接

主办 auto-notes，NOTES-009 r1。实际源、锁、可执行件及原始材料见 §9，执行机和构建机均为 Spark ARM64 GNU。T-01～03 完成，AC-01/02 有工作证据，V-03 现场四格 0/4 未执行。受检 CPU 活动、控制事件、无宿主和数据库打开均不抵扣真窗。用户指定等通知，未调用 X11 按键、剪贴板、输入法或截图。保留在途 P 和独立 main，暂不执行复审、合入、归档或清理。

|接手方|版本与验证预期|状态与回退|
|---|---|---|
|S5b · Spark 开发|参照 46658d9、UI c2234fef 及上述固定依赖。认 015-notes 对应 notes，分清合并后端和 HTTP 服务。保留独立目录、旧稿、失败时的草稿、下一次编辑和重开。核正确的 Todo 降级与附件|仅无窗口部分已有本地结果。输入、渲染、设备和真实主窗口仍待本案。差异须重验，回退 70cc028 应用和原依赖。|
|W3a · UI-278 · Windows-native|以 Windows 实际采用的产品 commit、主题和工具为准。验证中文组合输入、两模式、文件权限拒写、重试重开、退出，核 APPDATA 和覆盖，分列原生缩放。Linux 的 /proc、chmod、开发包不能套用|待 Windows 复验。失败保留上一件 Windows 候选，隔离数据。|
|W3b · OS-102 · Aunix-x64-Wayland|按 OS-100 的 H3 实装来源核同一 Notes 和服务。逐代验菜单/CLI × 两模式，核 XDG_DATA_HOME/autoos/notes 注入、真实输入法、焦点、附件、拒写恢复、搜索与回退，复验包/服务身份与跨代重开|未验。ARM64 包不进入安装，保留前一代已验 x64 候选。|

交接仅在本仓记录，本轮无对外发送。任一产品字节、工具、依赖锁、入口、窗口协议或部署路径改变都要对受影响动作复验。目标端独立签收。本案没有改 B05、发行包、跨端规格或共享协议。

### 2026-12-20 · work · T-04 · V-03 · AC-03

用户随后明确“现在可以开窗了”，仅操作本案窗口。Ubuntu 24.04.3 LTS，6.11.0-1014-nvidia，aarch64，页 4096。Xorg 活动解锁会话 9776，XTest 逐键送入当前焦点窗口，IBus libpinyin。按 UI-277 核登录代次、实际进程树、/proc 启动时间和 exe、XID 和 _NET_WM_PID、active 和焦点、RQ 监听者。只取客户区像素。探测早于窗口出现、AV 多线程子进程未枚举完全时，守卫拒绝输入。改查各线程 children 后核实。桌面设置、用户配置和剪贴板未改。

**实测引出的修复。** 基线 A2R 独立窗 c1/c2（108.638/45.686s）能编辑、失败保稿、保存和重开，但左栏缺失。AV 独立窗 a1（116.500s）同现。原 `sidebar_provider` 作为编辑区的并排兄弟使用 w-auto，内列的 w-80 未能为外层留出宽度。产品修复 d3085c8bda38875581ceaae38e82ad98c85ebf81 仅在 src/front/sidebar.at 让 provider 对齐内列宽度、高度和禁止收缩，保留既有消息与数据合同。两轨分别在补丁后重新核实左栏、搜索和主编辑区。以上基线不计入下表。源树 Git 4c91f1619b541d79765f13dc10006b753daedaa9，S/auto-notes 与 P/v2/auto-notes 的 src、pac 和 vendor 同一内容。独立 clone 为唯一写入仓。父仓 gitlink 和只读检出仍是 78d2b4a77a9a604708bd6cd4eeda03ebf69538b2。

**受检应用。** V-01 复核。P/v2 以相同工具和锁 emit，28/28 源清单仅 sidebar.at 改为 a07351e1700817b2c371630dbc10e69d8a25971c13142b264d115b4835fa8799。source 9e7d9a398d1e9b28718814f80997f6d88e533dc20badb6c34b9674b041030d63，生成 Rust 04a523549e9327228b10f83644b264def2bc7e15fb4f5b6ed8e182a2fd8b3845。按指南制备，本次将应用的 cargo build 换为 cargo rustc 同参数加 `-- -C strip=debuginfo`，保留 dev，减小真窗逐次校验体积。emit 31.779s、编译 30.250s、finalize 16.264s、verify 6.678s，均 rc0。AArch64 ELF 与只读包同为 6a9ba49730cb40d2e379dcfc1f9370d4daa059eec016733bbad0b3c06886917f，manifest 52ec53558c87aa095c4876d8c78bf9f4de8f5f1aafd266fcbda1f0bf8cf8a2ec，外部 release 7c14d7abb50a2c212133d1ed644197ec2bdc20dab74bdb24c03a74efa0b0f5f9。readelf 动态依赖 libssl.so.3、libcrypto.so.3、libgcc_s.so.1、libm.so.6、libc.so.6、ld-linux-aarch64.so.1。AV 每代均从 S/auto-notes 原样入口确认 package、merged、assembly_verified、library_verified 和 completed，后端 ready 各 80.310/80.436/80.349/80.721s（i1/i2/q1/q2，已经包含在表中）。

**窗口试跑。** d1 使用原 RQHost 默认软件路径 tiny-skia，480×320 空间不足，调至 1280×800 后在输入焦点切换中观察到首字母 z 直入和 z中文，仅建空行，133.426s 后正常关窗，不计通过。改用现有开发配置，RQ 客户和宿主均指定 `ICED_BACKEND=wgpu AUTO_VM_WINDOW=1280x800`，等焦点稳定后输入。两项条件都变更，未单独归因。四格实际均为 X11，2560×1600，NVIDIA Tegra NVIDIA GB10、Vulkan、wgpu present。q1 首拍尚未绘制，首次点击 Save 后过早读库仍为 1，等 Saved 后复核为 2，未连点。

**最终真窗台账。** 每行各两代，时长为启动至退出墙钟，含应用制备、交互、人工核图和等待，不能作为日常用例性能。8 次启动，8 次正常退出，4 次 RQ 宿主正常退出。记录按客户 PID、窗主 PID、XID 绑定，复用的 XID 不能单独标识进程。摘要为拒写和重开两张图 SHA256 的前 16 位。

|格及隔离 HOME（P/live 下）|客户 PID|窗主 PID|XID（十六进制）|时长 s|拒写、重开图|
|---|---|---|---|---|---|
|s1/s2 A2R 独立 user-s|3995739 → 3996751|同客户|6000004 → 6000004|33.500 / 26.059|7a3e820489db2bf4 / 595ac3ec8bb1251d|
|i1/i2 AV 独立 user-i|3995004 → 4003264|同客户|6000004 → 6a00004|124.161 / 103.688|6f91abc3a081034e / 67e5a077cd962f9b|
|r1/r2 A2R RQ user-r|4011839 → 4041315|4011714 → 4040361|6000004 → 7000004|56.480 / 39.057|1578478ae0f7af9f / 68d374e811052790|
|q1/q2 AV RQ user-q|4011971 → 4027901|4011874 → 4027855|6e00004 → 6000004|170.536 / 160.278|f2ee46a9b7d20e09 / b1e94818f985e2d3|

- **4/4 正文。** 全部由 New note 空行进入 n-1、legacy_id 1、修订 1。标题输入 zhongwen 后 Escape，再输入并空格提交“中文”。正文 qingshan 提交“青山”，Save 至 2。继续 lvshui 组成“青山绿水”。以 deny_writes 暂时撤掉本目录和 DB 写权限，点击 Save，等 4s 取错误状态。四格均肉眼可见 Unsaved changes、Save failed. Retry or discard. 和完整第二稿。只读 SQLite 快检、原行与回执逐一相同，仍是“青山”及修订 2。finally 恢复权限后不重输，只再点一次 Save，第二稿入库为 3。追加换行和 xiliu 得“青山绿水”加 LF 加“溪流”，再保存到 4。四次成功回执依次 ui-new-1、ui-edit-2、ui-edit-3、ui-edit-4，唯 i 组第三次为 ui-upd-3，完整 doc_json 对应四版。未将受阻的发号当成已取得的请求号。预发同号重放另见 HTTP。
- **4/4 重开。** 独立窗的 NOTES_DATA_DIR 为 HOME/笔记，RQ 清除覆盖和 APPDATA 后为 HOME/data/auto-notes/data。每个 HOME 只有一份 inbox.db。各新 PID 打开即显示原中文、正文两行和左栏，读库同路径、同 ID、同第 4 版、同四份正文回执。搜索“溪流”命中，追加 9 显示 No matching notes，退格再命中。q2 停在无结果查询时启动 r2，核焦点为 r2，输入只到 r2，关 r2 后 q2 仍为“溪流9”，退格恢复。两者独立宿主。末窗关闭后 HostLost EOF，客户最后记录的 revision 为 16/4/2881/2691（r1/r2/q1/q2，非文档修订）。私有 n9 加实例名端点在 P/x实例名/autoos-rq，客户位图 PID、采纳、最后一窗及退出均已核。最初把 socket 文件存在等同监听，审计失败。实查 /proc/net/unix 无这些端点，宿主和客户均消失，残留文件随 P 清理。
- **附件与媒体。** r1 和 q1 退出后分别用同源 HTTP 开两组 XDG 目录，4016549/37875 和 4026381/58595（PID/端口），上传青山.txt，list 和 raw 复核 19 字节 b531fcfb777a31689c179171c5d9d830b8aca78f246660eb2d3b076540ab1988，服务已回收。r2 和 q2 各点 Quick card 看到同名附件及 /api/assets/v1/a-1/download。ui-asset:spark-window 只算 asset_attach。未点外部下载。卡片内部分窄控件及 A2R 两个空白按钮标签不签完整布局。图片字节、解码和静音管线按 T-03 分列。
- **可见性与未验范围。** 实际拼音提交、Escape 后无残字和焦点隔离有证。四组客户区预编辑和取消截图相同，没有采集独立输入法候选窗，预编辑可视性未证。默认暗色与主题包有证，s2 侧栏 Theme 未见整窗切换，q2 顶栏切换仅见图标变化。主题整窗换色、默认小窗软件配置和卡片非编辑控件外观交 Notes/UI 在 S5b 以同控件重放，分别核实际色值、尺寸和文字、失焦再输入。未验系统剪贴板、拖放、文件对话框、声音外放、图片在应用内显示、Web 端和其余设备。它们不计 S2e 中文编辑闭环的通过数。
- **审计。** P/live/audit.py 复核输入身份、8 代归属、39 次磁盘快照、105 张本窗截图及局部图的 SHA256、每次失败前后和保稿重试之间零按键一次点击。缺修订、重复回执、正文错三份变异均拒绝，命令 0.075s。现场正例仍按实图核读。旧候选 d1/c1/c2/a1 均与最终四组分开。

### 2026-12-20 · work · T-05 · V-04 · AC-04 · 里程碑双端交接

**冻结复验。** 编译和测试前查全机，AV q2 前避让其他 Cargo 测试 18s。后续遇到 ace-native、ace-stdlib-conformance 时先做现成包现场验证。最后制备和整组开始前 ps/pgrep 均空闲，分别等待 0s。未用其他计划的 target。dev 下以 V-01 新生成的 P/v2/gen/src/main.rs 原样重编 spark-editor-test（Cargo.toml、锁和 driver 与前轮一致），19.783s，fresh=false，7646ca932ede8915e681b27d17778d2ab32bc82d40ceeb8aa641cacd8ffbd07a。应用和 driver 两次 Cargo JSON warning 各 583/584，按 code 和 message 多重集无增减，driver 自身主 span 为 0。AV 生成库既有警告 123。应用后端源无变更，独立服务复用已绑定的 23742390 件。

P/final.sh f2 顺序执行上表 5 个反控和 4 个 CLI，9/9，排除 0，rustfmt rc0，整段 2.426s。发现 0.031852s，单测按上表列名顺序分别 0.000168/0.000069/0.000051/0.000034/0.000215s，执行共 0.000631s，命令 0.067s。服务覆盖 58731 → 33267 用 0.414285s（命令 0.465s），XDG 46985 → 36331 用 0.437480s（0.492s）。编辑器覆盖 4050443 → 4050444 用 0.649100s（0.693s），XDG 4050493 → 4050494 用 0.648433s（0.696s）。含子进程、回收与数据核对，格式 0.013s。新增日常用例无内置构建。旧生产入口的实机人工集成时长另见 T-04。

**交接更新，取代先前待窗状态。** S5b 在 Spark 本地可按 d3085c8、T-01 固定依赖和[指南](../../guides/spark-notes.md)重建。使用手工制备的 dev 服务与实包，不分发 P。四格通过仅限所列配置，S5b 另核上列未验项。W3a UI-278 与 W3b OS-102 分别按上表复验，新增核对 sidebar_provider 列宽、搜索正负控与显式 RQ 尺寸。OS pin 未采用本次产品修复，复用旧 pin 必须披露差异。回退 70cc028 和上一组依赖会恢复左栏问题。Windows、Aunix 均未验，未改发行入选与 OS 装配，未推送。

**拟沉淀。** 无公共契约增删，仅恢复既有搜索布局，spec 元数据维持空集。merge 在 docs/specs/notes/standalone-runtime.md 追加当前 Spark 开发入口、原生布局和数据落点说明，docs/roadmap-v0.6.md 单列 Spark 结果与发行边界，修正指南及计划归档互链，语言仓 docs/design/strategy/v06-m35-delivery-roadmap.md 只回填 S2e 指针、进度与对应统计。原始合同 0902cc7 的 §1 至 §9 标题（含），将任务勾选归一为空框后 SHA256 8e9c53763d27ba3bc18f9c291be261f549750e159b1c3d45d802138fdf594f3b。未改变批准范围。

stage: work · NOTES-009 r1 · outcome: pass · next: final review。AC-01～04 已交证，AC-05 留 merge。用户随后通知解除早期空档阻断，本案窗口全部关闭。

### 2026-12-20 · stage: review · review_scope: final · outcome: pass

NOTES-009 r1，AC-01～04。独立上下文 notes009_review 只读复核 main 74bb8567fdb8504c1b6370328426a04e22385ea8，合同 8e9c5376，复核实图、实库、反控及拟沉淀。详见[正式复审](../../reviews/plan-009.md)。本回执提交仅文档。next: merge，AC-05。

### 2026-12-20 · stage: merge · T-07 · AC-05

- prepared / landed。独立 main 按 auto-os §2.1 顺序提交。产品 d3085c8、测试 46658d9 已在 74bb8567fdb8504c1b6370328426a04e22385ea8，复审 5641f3100120be25b9b74da110bb93fbf3511f0f 仅文档。无临时分支、变基或待合工作树。核 HEAD 祖先、src、tests、vendor、pac 和锁未变。复用同一冻结输入的 f2 与八代真窗，独立重放见复审。补核四格首稿、失败、重试图的错误区域，拒写才出现红色，最后一稿与重开正文像素相同，0.854s。
- canonical_verified。[原生运行说明](../../specs/notes/standalone-runtime.md)与[产品路线图](../../roadmap-v0.6.md)已落 efe35b26b7ae5c75f43e8852c34a9779f704f0e3。Git 内容 SHA256 分别 ee5be617c58fdaef48e929cbacc84e1432d49eba27f5a8398f022931f3aa4700、9f62b924f2858a11da8b911affb0ecb9a83944bc07092776e37ea966455eaaae。仅补现状和复测边界，未改共享协议。
- archived。按本仓 archived 路径归档，更新指南和正式复审链接，见[交付报告](../../reports/plan-009.md)。归档提交 12f56c8cf5c96fc3c11b2f4427de257b3e585f26。

- 联合路线。仅在 auto-lang 的 docs/design/strategy/v06-m35-delivery-roadmap.md 主检出簿记 S2e，28c99b70834e03ebb135ea23a2bbc1eb55da29fb。归档、报告与指南三链有效，当时表内归档及未归档计数 33/7。无语言仓计划、代码、批量或框架专树。未改变其他交付单元。
- cleaned。确认所有计划专用输出均在 P。逐项核对 src 和 first-lang、host/native/back-cache、http/merged、gen/guide/probe/editor、两版 candidate、v2、开发调用器与生成日志、服务和编辑器各轮数据及测试输出、live 下的 Python 依赖、启动状态、图像、附件和合成 HOME、各代 x 开头的运行目录、无显示入口与媒体临时件。未建跨盘、系统安装或另存副本。共享 Cargo 包缓存、独立 Git clone 和组合检出均未清理。复核同 UID 可见 cwd、exe、fd、maps 无占用，/proc/net/unix 无监听或连接。没有嵌套挂载或符号链接，265 个多链接 inode 的所有名字均在 P。只恢复两套只读开发包目录的 owner 写权限，清除本案 113767 个普通文件、21127 个子目录及 10 个无监听 socket 节点。文件按路径计 40805475440 字节，按 inode 去重 36834449523 字节，文件分配块计 37096038400 字节。删除用时 3.06723s，P 和空父目录均消失。.retention/policy.json 本条从 scopes 移入 deleted，无持有。未移除任何 Git 工作树或分支。

stage: merge · NOTES-009 r1 · outcome: pass · AC-05 完成。7/7。仅本地提交，未推送或发布，未改 gitlink。复测从固定输入重建。

## 10. 待澄清事项

无待用户决策项。现场条件、未验边界和目标端交接见 §9。
