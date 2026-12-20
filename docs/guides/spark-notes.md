# Spark 上验证原生 Notes

[NOTES-009](../plans/archived/009-m35-spark-notes.md) 记录本轮版本、验证范围与未决项。这里只用 Linux ARM64 的开发配置。所有命令先核主机空档，按顺序运行。测试不会为缺失的二进制触发构建。

## 准备同源输入

在独立产品 clone 的根目录执行。令 `P` 指向已登记的仓外空目录，`S=$P/src`。按计划 §9 从各仓固定提交用 `git archive` 展开到 S 下同名目录。产品只取受控文件，保留 `pac.at`、`vendor` 和完整 `src`。使 `$S/auto-todo/src/front/components` 可解析。不要在 OS 组合检出运行生成器或 AutoMan。保留主仓与镜像版本、Cargo 锁、工具和产物摘要。

先核工具链版本能否编译 Notes。auto-ui `a084f29692`（UI-284、UI-285 之后）把 `for t in n.tags { if t == .active_tag }` 一类两个 str 的比较发射成 `&String == String`，并给 `tg != t` 加上 `.as_str().unwrap_or_default()`，原生 crate 报 5 个 E0277/E0599。同一产品源在 auto-ui `c2234fef02`、auto-lang `6fa63e219d`、auto-man `664b9adc6` 下正常，源清单摘要相同。NOTES-010 的候选用后一组制备，见[计划 §9](../plans/010-m3-notes-installed-recovery.md)。改用主线工具链前先重跑本节的 emit 和编译。

```bash
set -eu
repo=$PWD
export S="$P/src" APP="$P/src/auto-notes"
export AUTO_LANG_ROOT="$S/auto-lang" AUTO_WEB_ROOT="$S/auto-web" AUTO_UI_ROOT="$S/auto-ui"
export AUTO_UI_ENGINE=ace AUTO_UI_BACK_TOPOLOGY=merged
export AUTO_UI_TOOL_BIN="$P/host/debug/auto-ui-tool" AUTO_BIN="$P/host/debug/auto"
export TMPDIR="$P/tmp" AUTO_GENERATED_TARGET_ROOT="$P/back-cache"
mkdir -p "$TMPDIR" "$AUTO_GENERATED_TARGET_ROOT"
maker="$P/host/debug/emit-aunix-a2r-app"
(cd "$S/auto-ui" && cargo build --offline --locked -j5 -p auto-ui-tools --features linux-x11 \
  --bin auto-ui-tool --bin emit-aunix-a2r-app --target-dir "$P/host")
(cd "$S/auto-ui" && cargo build --offline --locked -j5 --manifest-path ../auto-man/Cargo.toml \
  -p auto --bin auto --target-dir "$P/host")
```

## 分清三个入口

- 独立服务使用合成数据和动态回环端口，核 `/api/health` 的 `notes.fpack/1`、`/api/v1/status` 和实际监听 PID。OS 清单把这个 daemon 记为 `015-notes`，默认 17819。测试直接启动同源生成的 dev 后端。无需占用默认端口，也不更新 daemon 安装件。
- AV 在 `api: "rust"`、merged 下进入受检包会话。AutoWeb 装配 cdylib，AutoUI 注册到对应 API，进程内请求来自 `native_proxy`。独立服务的响应不能证明此会话的 UI 调用。准备时独立指定 `AUTO_RUST_WORKSPACE=$P/merged`。首建可能因生成锁新增 tower 触发装配拒绝，核差后保留新锁再运行同一入口。不得跳过新鲜度检查。
- Linux A2R 开发包使用 UI-276 的多单元 `rust-ui` 发射器。检查生成源码中 `EditorPanel → NotesStore → update_note_r → api_impl → db → repository` 和 build-record 的 services。当前显式窄配置 `--emitter checked-a2r` 拒绝 view。默认 auto 对真实应用选择 rust-ui。记录实际发射器。计数器输出的 handler 数不是本应用的状态判据。

### 独立 HTTP 准备

使用同版 AutoWeb 的公开 `auto_web::generate_api(Path::new(&app), "rust")` 并断言 `backend_generation_is_fresh`，令 app 为 APP。可从 UI 构建的已锁定 rlib 调用，或构建如下仓外一次性调用器。使用新建空的 P，输入工程和交付工具不写用户配置。以下预设 Cargo 已缓存相应依赖。若只缺生成工程的新依赖，先核离线 metadata 的缺项，再按已生成锁补齐。

```bash
export AUTO_RUST_WORKSPACE="$P/http"
mkdir -p "$P/generator/src" "$AUTO_RUST_WORKSPACE"
cat >"$P/generator/Cargo.toml" <<TOML
[package]
name = "notes-http-generator"
version = "0.1.0"
edition = "2021"
[workspace]
[dependencies]
auto-web = { path = "$S/auto-web/crates/auto-web" }
TOML
cat >"$P/generator/src/main.rs" <<'RS'
fn main() {
    let app = std::path::PathBuf::from(std::env::var_os("APP").unwrap());
    auto_web::generate_api(&app, "rust").unwrap();
    assert!(auto_web::backend_generation_is_fresh(&app));
}
RS
cp "$S/auto-ui/Cargo.lock" "$P/generator/"
(cd "$P/generator" && cargo metadata --offline --format-version 1 --filter-platform aarch64-unknown-linux-gnu >"$P/generator.json" &&
  cargo run --offline --locked -j5 --target-dir "$P/host")
cp "$S/auto-ui/Cargo.lock" "$P/http/"
(cd "$P/http" && unset CARGO_TARGET_DIR && \
  cargo metadata --offline --format-version 1 --filter-platform aarch64-unknown-linux-gnu >"$P/http.json" && \
  cargo build --offline --locked -j5 --message-format=json >"$P/http-build.jsonl")
unset AUTO_RUST_WORKSPACE
```

从 Cargo JSON 的唯一对应 bin 获取 `server` 和本次编译摘要 `server_sha`，核生成记录、API 源和 ELF。服务名中的项目哈希随路径改变。独立 HTTP 和 AV 应当分别保有自己的生成目录及锁。

### A2R 开发包和编辑器测试准备

```bash
triple=aarch64-unknown-linux-gnu
dev=(--package-target spark-arm64-dev)
"$maker" emit "${dev[@]}" --project "$APP" --app-id notes --workspace "$S/auto-ui" \
  --out-crate "$P/gen" --json-out "$P/emit.json"
cargo metadata --offline --manifest-path "$P/gen/Cargo.toml" --format-version 1 \
  --filter-platform "$triple" >"$P/native.json"
cargo build --manifest-path "$P/gen/Cargo.toml" --offline --locked -j5 --target "$triple" \
  --target-dir "$P/native" --bin autonix-notes --message-format=json >"$P/native.jsonl"
elf="$P/native/$triple/debug/autonix-notes"
mkdir "$P/candidate"
pkg="$P/candidate/notes"
rel="$P/candidate/notes.release.json"
"$maker" finalize "${dev[@]}" --app-id notes --elf "$elf" --build-record "$P/gen/build-record.json" \
  --staging "$P/staging" --target-dir "$pkg" --release-out "$rel"
chmod -R a-w "$P/candidate"
"$maker" verify "${dev[@]}" --pkg "$pkg" --release "$rel"
```

先核 source-manifest 每行及整个文件哈希，deps 下 stylekit、themes 对应 APP/vendor，workitemsfp 对应兄弟 Todo 组件。比对 build-record 的 a2r_lib_rs_sha256 与 gen/src/main.rs。核 Cargo 依赖增量及 ELF 路径和架构。保留原包，测试工程另取包名，唯一事件入口来自原样生成的 Rust 文件。

```bash
export NOTES_GENERATED_RS="$P/gen/src/main.rs"
mkdir -p "$P/editor/src"
cp "$repo/tests/basic/spark_editor.rs" "$P/editor/src/main.rs"
sed 's/name = "autonix-notes"/name = "spark-editor-test"/g' "$P/gen/Cargo.toml" >"$P/editor/Cargo.toml"
sed 's/name = "autonix-notes"/name = "spark-editor-test"/g' "$P/gen/Cargo.lock" >"$P/editor/Cargo.lock"
(cd "$P/editor" && cargo metadata --offline --format-version 1 --filter-platform "$triple" >"$P/editor.json" &&
  cargo build --offline --locked -j5 --target "$triple" --target-dir "$P/native" \
    --bin spark-editor-test --message-format=json >"$P/editor.jsonl")
editor="$P/native/$triple/debug/spark-editor-test"
sha256sum "$editor"
```

从本轮已核编译输出固定 `editor_sha`，重放时不能将未知二进制现算的哈希当成独立预期。

## 无窗口快速回归

使用普通用户，要求 Linux /proc、Python 3.11+。每次给新的输出目录。两条测试分别产生两代进程，程序检查结束后自行回收。服务测试还核 Todo 失联、请求重放、同号异文拒绝和附件原件。

```bash
python3 -B -m unittest discover -s tests/basic -p test_spark_notes.py
for mode in override xdg; do
  python3 -B tests/basic/verify_spark_notes.py --server "$server" --sha256 "$server_sha" \
    --mode "$mode" --out "$P/service-$mode"
  python3 -B tests/basic/verify_spark_editor.py --editor "$editor" --sha256 "$editor_sha" \
    --mode "$mode" --out "$P/editor-$mode"
done
```

对照服务端 `loaded`、`data_dir` 和实际唯一 inbox.db。省略覆盖时不传 APPDATA，预期为 XDG_DATA_HOME/auto-notes/data。OS 安装态采用 autoos/notes 时需由启动器显式传入 NOTES_DATA_DIR。不要用测试目录探查真实用户资料。

NOTES-010 增补四条无窗口入口，输入同上，`--out` 的父目录需已存在。

```bash
python3 -B tests/basic/verify_spark_roots.py --server "$server" --sha256 "$server_sha" --out "$P/roots"
python3 -B tests/basic/verify_spark_stale.py --case stale --server "$server" --server-sha256 "$server_sha" \
  --editor "$editor" --editor-sha256 "$editor_sha" --out "$P/stale"
for case in revision lock attachment; do
  python3 -B tests/basic/verify_spark_stale.py --case "$case" --server "$server" \
    --server-sha256 "$server_sha" --out "$P/$case"
done
```

- `roots` 在同一隔离 HOME 并排放开发默认、启动器注入的 autoos/notes 和显式目录，各放一条不同笔记，再按五种环境变量组合启动。每次只打开预期的一份并读到对应笔记，其余库的 SHA-256 不变。空 NOTES_DATA_DIR 按未设处理，回落到 XDG 默认；设 APPDATA 而无覆盖时打开 APPDATA/auto-notes/data，不复用另外两份。
- `stale` 让服务在编辑器会话持有旧稿期间提交新修订。编辑器保存得到 conflict，草稿、修订 1 和库保持不变，原样重试仍被拒。DiscardDraft 读回服务端正文，之后的编辑保存到下一修订并在新进程读回。
- `revision` 用新请求号带旧 expected_revision，须返回 revision_conflict 且库不变。它与同号异文的 request_conflict 是两种拒绝。
- `lock` 由第二个 SQLite 连接持 BEGIN IMMEDIATE。服务等待 busy_timeout 后返回 second_writer，无回执；释放后同一请求提交一次，重放返回 replayed。耗时约 5 秒，几乎全部是该等待。
- `attachment` 上传中文名的 UTF-8 文本文件，重启后 list、raw 与原件一致。附件回执不改正文修订。

A2R 包的 FeaturePack 组件不向宿主发回调：`FpNoteEditor`、`FpWorkItemsPanel` 和 `NotesWidget` 以空本地臂加 msg 型 prop 声明回调，rust-ui 发射器把它们编成空操作，`__callback_events` 保持为空。显式调用回调的 `NavTree` 不受影响。上述用例因此只驱动主编辑器和 store，不覆盖包内的 FeaturePack 编辑区和工作项面板；缺口见[计划 §9](../plans/010-m3-notes-installed-recovery.md)。

### AV 的无窗口复核

需要复核 AV 调用时，按 AutoUI 的 `crates/auto-ui-runtime/examples/merged_rust_backend_probe.rs` 和 `tests/ace_acceptance.py` 中的业务判据，在仓外同版开发测试工具中分两层验证。这里的后端制备会编译，必须独立计时。

1. 调 `auto_web::api_gen::prepare_merged_backend(APP)`，保留注册守卫，使用 `native_proxy::register_checked_rust_backend` 绑定 APP/src/back/api.at。首层调用 `open_checked_file_session`，核本地 base_url 端口 0。用 `native_json_for_tests` 投递 `auto.http.get-json.v1`、`post-json`、`put-json` 操作。按服务检查的 edit/reopen 序列在两代进程内核对。独立 multipart 和 raw 验证只计 HTTP。
2. 编辑器层注册同版后端，`NodeDesktopBridge::load_app` 接 APP/src/front/app.at、实例数 1 和原样源码，调用 open。用 `ScriptStep::AwaitAction` 在下一 tick 依次处理 NewNote、EditTitle、EditBody、SaveDraft。每次 step 到 script_settled 后存 evidence，确认最后的 package_events 与消息同名且 terminal=Ok。失败的保存也要等到终态。核 sessions 的 package_states[0] 中 st_draft_body、st_draft_revision、st_dirty 和 st_conflict，frames[0].labels 核 Saved 或 Save failed。绝不能仅检查历史事件中曾出现某一值。
3. 用服务测试的 A、B、C 和 deny_writes，在第二稿拒写和重试之间保留同一会话，不重新输入。每次用独立 SQLite 只读连接核 note_id、revision、body 和 requests。close_session 后新进程 load_app 同一目录，执行 SearchChanged。核正文、修订和 st_search。受控事件及帧标签只能证明包业务路径，中文输入法、焦点和可见性需要下一节的实际窗口。

## 真窗步骤

只在用户明确通知的空档执行。参照 auto-ui/docs/guides/spark-counter-matrix.md 核登录和焦点，禁止向未知归属窗口投递。每格使用独立的 XDG、短运行目录、私有 RQ 名、无真实凭据的环境和新数据，按实例保存入口记录。关闭和重开保持相同数据目录。错焦、锁屏、用户活动或归属变化立即停止输入。

|入口|窗主与独立观测|
|---|---|
|在 APP 中运行 `"$AUTO_BIN" run -r av --av-window independent`|核受检进程、package 入口和 merged 后端。实测中文预编辑、取消、提交。|
|同上改为 `--av-window rq`|先用 `"$AUTO_UI_TOOL_BIN" rqhost --pipe "$AUTO_RQHOST_WELLKNOWN"`。核监听者、采纳、两个焦点和搜索隔离。|
|`"$maker" launch-dev "${dev[@]}" --pkg "$pkg" --release "$rel" --render-mode independent`|核实际客户进程、只读包及写失败。|
|同上改为 `--render-mode rq`|先启独立 RQHost。核重启后的代次、附件访问、映射和监听回收。|

每格核新建 → 中文标题和第一稿 → Save → 第二稿。仅将本格私有 inbox.db 和数据目录暂时去掉写权限，显式 Save。等待终态，拍本窗，核 Save failed、第二稿可见、原正文和修订、无新增成功回执。在 finally 中恢复原权限。原稿重试一次，再改含换行的第三稿。关窗后以新 PID 重开，搜索“溪流”，比对同一 note_id、revision、正文和数据库路径。另记主题、输入通道、剪贴板、拖放、文件对话框、实际渲染器、GPU 与软件回退。只在本案隔离资料和获准输入范围操作。除非取得真实窗口证据，不签真窗、安装或目标机结果。

### Spark X11 的复测条件

1. 保留系统登录、IBus 和 X11 认证。为本次进程新建私有 HOME、XDG_DATA_HOME、XDG_CONFIG_HOME、XDG_CACHE_HOME 和 0700 的 XDG_RUNTIME_DIR。制备工具若需原有离线缓存，在改变 HOME 前固定 CARGO_HOME 和 RUSTUP_HOME。清掉 WAYLAND_DISPLAY、WAYLAND_SOCKET、APPDATA、预制后端、脚本注入和 NOTES_*，只给独立窗重新设 `NOTES_DATA_DIR=$HOME/笔记`。RQ 保留 XDG 默认值。设 WINIT_UNIX_BACKEND=x11、XMODIFIERS=@im=ibus、AUTOUI_MCP_PORT=0，Todo 指向独占但未监听的回环端口。
2. AV 使用已准备的 `AUTO_RUST_WORKSPACE=$P/merged`，设 `AUTO_UI_ACE_ENTRY_TRACE` 到当代新的记录文件。按上表从 APP 对应目录运行，等待受检 merged 后端装配与动态库校验完成，另计启动中的编译。RQ 两端同时设 `ICED_BACKEND=wgpu AUTO_VM_WINDOW=1280x800`，用新的同名私有端点配对，核监听 PID、采纳、客户位图、GPU 和 present。默认 480×320、软件渲染及其他缩放需各自验证。
3. 每次输入前核登录代次、活动窗口、焦点、XID、_NET_WM_PID、进程启动时间和 exe。RQ 的 X 窗属于宿主。限定到客户区采证。确认搜索框、列表和正文编辑器同时可见，侧栏不得被编辑器挤没。点 New note 后等标题就绪，输入拼音并 Escape 取消，再以 IBus 提交“中文”。正文依次用“青山”、“青山绿水”、“青山绿水”加 LF 加“溪流”。每次都等待文字或终态真正显示。拒写前后的 SQLite 行和回执必须相同，解除前保留失败画面。只点一次 Save 重试，不重新输入。空白新建算第 1 版，三个成功保存依次为 2、3、4。
4. 关窗后核旧进程和内核监听消失，再以新运行目录和相同数据目录启动。先核原文，再依次搜索“溪流”、“溪流9”、退格还原，预期命中、无结果、再命中。两窗隔离可在甲保留无结果查询时启动乙，仅向获得焦点的乙输入。关闭乙确认甲仍是原查询，全程核库。末窗关闭要等宿主和客户退出，检查 /proc/net/unix 和持有者后才能随隔离根清理残留的 socket 文件。
5. 复验附件时，在两代窗口之间对同一私有 XDG 根短启已核 HTTP 服务。参照 `verify_spark_notes.py` 的 multipart，使用 note_id=1、独立 operation_id、文件名“青山.txt”、text/plain、kind=file 和第三稿 UTF-8 原字节。核 list、raw 和 asset_attach，再停服务。重开后点 Quick card，核附件名和下载路径。附件回执另计，正文修订仍应是 4。
