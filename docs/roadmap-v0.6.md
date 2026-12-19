# auto-notes：独立可用性路线图

更新：2026-11-02。以Spec与真实交付为准，计划目标不表示已实现。

| 顺序 | 计划/成果 | 当前状态与边界 |
|---|---|---|
| 基础 | [001首轮能力](plans/archived/001-durable-inbox.md) | 001可靠Inbox已交付归档。原VM当轮boot限制已由004在当前工具链补齐（原生首启+全套件通过）。 |
| 当前优先 | [NOTES-004：独立启动与原生编辑恢复验收](plans/004-standalone-native-editing.md) | 双端门已完成：原生首启+autotest 19/19+r7反例11/11；Vue 31/31+battery+scratch 全绿；双端强杀重启下一次保存。execution_done，待独立复审归档。 |
| 之后 | AutoOS统一装配 | 另立统一OS计划，接收各app单独验证/推送的精确提交；本轮不改pin |
| Spark 开发 | [NOTES-009 原生 Notes](guides/spark-notes.md) | 2026-12-20 验证 ARM64 X11 四格中文编辑、拒写保旧保稿、重试和重开。RQ 使用 wgpu、1280×800。 |
| 之后 | Linux 发行 | Nix 与 COSMIC 的安装、采用和回退由对应目标独立验收。 |

复用001仓储/编辑器/正反例，补真实原生编辑、失败保稿、退出重开与下一次保存；004不等002/003。

002/003增强/跨app合同保持草案，004不以它们为前置；Reader→Notes交接不在本轮。

工作位D:/autostack/auto-notes独立clone main，实施与独立上下文复审顺序共用，一app一写入者。复用既有验证入口；真实UI/磁盘oracle对应本次源码和CLI/tool，无必需skip/零场景。失败控制要能检测实际错误，只回收本次进程/隔离数据，不清共享缓存。

本轮只规划/README/roadmap并push，不实现、不写现实现Spec/旧ledger或改001归档，不更新AutoOS子模块。Reader新目标由单独会话跟踪，Blog上游问题沿原合同继续，不作为本计划的全局前置。

[README](../README.md) · [现实现规范](specs/notes/durable-inbox.md)
