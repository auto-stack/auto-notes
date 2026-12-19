# NOTES-009 r1 独立复审

**结论为通过。** 2026-12-20，review_scope 为 final，outcome 为 pass。独立上下文 `notes009_review` 未参与实现，在 Spark 只读复核，主会话按复审回执落档。复审人没有另开窗口、重新编译或重启服务。现场判断来自原始客户区截图、进程日志、事件与实库，另做独立查询和反控。复审时全机存在 1406 的 cargo-nextest 和 Cargo 工作，未并发启动整组。

## 冻结范围

- [计划 §9](../plans/archived/009-m35-spark-notes.md) 的 AC-01～04。唯一工作位 /home/zpm/autostack/auto-notes，独立 main，基线 70cc02828ca74af1d766de7926e2365cb973ef29，reviewed_commit 为 74bb8567fdb8504c1b6370328426a04e22385ea8，首尾干净。产品修复 d3085c8，测试 46658d9。0902cc7 与冻结版的 §1 至 §9 标题归一勾选后 SHA256 均为 8e9c53763d27ba3bc18f9c291be261f549750e159b1c3d45d802138fdf594f3b。
- 采用计划 T-01 的 UI c2234fef、Lang 6fa63e21、Man 664b9adc、Web 10db1317、Down 48cd962f、Todo 6333ada 和原锁。Spark Linux AArch64 GNU，Rust dev，Xorg，RQ 指定 wgpu、1280×800。复审绑定 T-04 新输入 9e7d9a39、Rust 04a52354、ELF 6a9ba497、清单 52ec5355 和外部回执 7c14d7ab。独立服务为 23742390，生成编辑器为 7646ca93。

## 逐项核验

|验收项|独立观察与判断|
|---|---|
|AC-01|父仓和 detached 78d2b4a 与旧产品同树 d481fac5。当前 src 树 4c91f161。28/28 源文件逐一核 Git、镜像与清单，包括主题、stylekit 和 Todo。AV 每代 package、merged、校验库与 completed 齐备。A2R 为多单元 rust-ui，services 为空。错架构、模式、摘要和缺宿主原始拒绝可复核。显式窄 checked-a2r 未通过。|
|AC-02|检查 tests/basic 的真实回环监听归属、拒写恢复、重放、异文同号、重开、附件，及生成编辑器的 dirty、conflict、修订和内容断言。四份 f2 库符合各自历史。核 RGBA、19 字节对象和原件，未把初始化或模拟当成实测。|
|AC-03|独立目读旧 a1/initial、c2/restart 和修复后四格各 refused、retry、restart、miss、match，另看 q2/passive 与 q2/r2 card，共 25 张。对照键序、时序、客户与窗主、独立查询的四个唯一数据库、八代末次快照、全部 doc_json 和两份附件。拒写前后修订 2 和回执不变，失败画面保留第二稿。无新键入，单击保存到 3，再编到 4。重开同 ID、两行同文，搜索命中、未命中、恢复。|
|AC-04|对照 [复跑指南](../guides/spark-notes.md)、缺稿和错历史反控、启动预备及时间。S5b、W3a、W3b 有可重建来源、目标验收和回退。未用本机结果替代部署。|

### 实际复核计时

- 复用 work 冻结 f2 的 9/9 和原始现场，不重复计数。独立运行 `python3 -B P/check.py`，5/5，排除 0。发现 0.032873s，运行 0.000629s，整命令 0.071s。按 §9 单测顺序各 0.000153/0.000069/0.000052/0.000038/0.000220s。
- 现场审计 8 代、39 次数据库观察、105 张图及局部图和三种变异 0.079s。AV 状态 9/9 和六变异 0.074s。另写只读查询核四库、按键与对象 0.028s。源清单 0.061s，工具、锁和二进制等 11 件重算 1.091s，文链、AST、PID、UDS 和输入树 0.182s。上述仓外工具的重建判据保留在计划和指南中。
- 核 Git、源、两版诊断多重集、实库、RGBA 0.167s。原生与编辑器既有警告各 583、584，变化均 0，新增 driver 主 span 为 0。rustfmt --edition 2021 --check tests/basic/spark_editor.rs 用 0.022s。git diff --check 通过。其余发现和清理含在各命令内。

## 遗漏、风险和文档范围

唯一产品差异在 src/front/sidebar.at 的 provider。它在 src/front/app.at 中与正文并列，给外层保留与内列相同的宽度，恢复搜索和列表。未改业务事件、服务、存储格式或协议。未发现应撤销的绕过、未授权延期或阻断本案的缺项。

保留默认小窗软件配置输入滞后、预编辑候选未见、主题整窗换色未确认、卡片控件窄和部分按钮标签缺失的实测限制。复验条件见 §9 T-04，交 Notes/UI 及 S5b。剪贴板、拖放、文件选择、实际外放、应用内图片、Web、安装与 Windows/Aunix 仍待对应目标验证。

同意 merge 在 standalone-runtime.md 追加当前 Spark 启动、布局和落点说明，在产品 README、docs/README 和路线图区分开发与发行，在语言仓联合路线只同步 S2e 指针、状态和相应统计。三项 spec 元数据均为空，无公共合同变更。AC-05 由 merge 核对落点、归档与材料清理。
