---
plan_id: PLAN-010
status: drafting
feature_name: "M3 C03 · Notes 同版服务、中文编辑与重开恢复"
author: [Codex]
created_at: 2026-12-20
updated_at: 2026-12-20
plan_revision: 1
supersedes_spec_components: []
new_spec_components: []
touched_goals: []
affects: [auto-notes/notes]
current_step: 0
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

Notes、Rust、SQLite、FeaturePack、输入法、文件与 HTTP 服务。Spark 使用 Linux ARM64 原生工具。涉及目标系统时，由 Windows 侧在 Aunix x86-64 上单独回验，记录两端的来源差额。

## 4. 需求分析与背景调查

[联合排期](../../../auto-lang/docs/design/strategy/v06-m3-delivery-roadmap.md#wave-3) · [状态与执行顺序](../../../auto-lang/docs/design/strategy/v06-m3-m35-execution.md) · [当前合同](../specs/notes/standalone-runtime.md)。规划时 auto-notes 为 `d58f3bcb68`，语言仓为 `00145dec1b`，UI 为 `8d42e2d4df`，AutoOS 为 `cddc39e38b`。开工时重新核对实际采用提交、依赖锁与活动写入者。

[NOTES-009](../reports/plan-009.md) 四格在 Spark 通过，OS 仍固定 `78d2b4a77a`。`d3085c8` 修复侧栏，`d58f3bcb68` 又更新编辑器。须对照 `src/front/sidebar.at`、`src/front/components/fp_editor.at` 和 [服务合同](../specs/notes/featurepack-service-and-editor.md)。

**前置和交接。** 先交候选、数据根规则与服务要求给 [OS-106 · D04](../../../auto-os/docs/plans/106-m3-first-integrated-image.md)，不等待安装机。接 B06 输入、[MAN-009 · B07](../../../auto-man/docs/plans/009-m3-public-av-a2r-rq.md) 入口和 D04 镜像后配合 [OS-107 · C02](../../../auto-os/docs/plans/107-m3-counter-installed-matrix.md) 核业务。

## 5. 详细设计

1. 区分显式目录、XDG 默认目录和历史数据。核实际存储进程读写位置，避免测试模式或工程目录成为发行数据根。
2. 同一保存意图重复提交、两个编辑意图竞争、拒写与恢复分别检查正文、revision 和草稿。用临时中文文本附件核资源进程。
3. 新旧入口交替打开同一测试副本，查侧栏、搜索定位与服务清退。

### 规范增量

SD-01 · 沿用 `docs/specs/notes/standalone-runtime.md`，本案验证既有合同，无新增公共行为。AC-02、03 的结果记入报告。若需要改变接口或扩大支持范围，先交责任仓复核并修订计划。

路线状态跟随实际证据更新，开发机、安装机及未执行项分列。历史归档保持原验收范围。

## 6. 测试设计

均待执行。按原配置记录主机、命令、退出码、实际分母、耗时、原始失败、重放、排除、产物摘要与回收。无样本、缺件或未触达业务保持待验。

按 [Spark Notes 指南](../guides/spark-notes.md) 用 `python3 -B tests/basic/verify_spark_notes.py --help` 核所需输入，分别走 `--mode override` 和 `--mode xdg`，在独立副本执行。Spark 的真实开发窗口结果先交 [OS-105 · S5b](../../../auto-os/docs/plans/105-m35-spark-apps-acceptance.md)。M3 安装态另按[应用启动合同](../../../auto-os/docs/specs/release/linux-app-launch.md)在 Aunix 普通账户用菜单和 `ui-desktop --launch-installed <id> --render-mode <independent 或 rq>` 核同版只读包，AV 从工程入口运行。分别记录业务状态、进程、窗口和 RQ 端点。

- **V-01**　核对产品与 OS pin，确认实际 AV、A2R、资源服务和 DB，另以错误配置验证不会误用旧库。
- **V-02**　独立窗和 RQ 各测中文预编辑、取消、提交、保存、按关键词定位、附件读回。切焦点不串字。
- **V-03**　普通用户拒写后原文、revision、草稿仍在，恢复可重试，陈旧版本不能静默覆盖。
- **V-04**　从只读安装件关窗、重开并重启回读。核端口与文件句柄释放，列服务缺件行为。

## 7. 验收标准

- AC-01 · work · V-01 核清来源、实际入口、依赖与原失败，具备可复建输入。
- AC-02 · work · V-02 四格均可见预期正文和正确附件，搜索及焦点准确。
- AC-03 · work · V-03、04 失败保留原数据，重开和服务清理通过。
- AC-04 · review · 独立复核实际生产与消费路径、差异、负控和 SD-01。未解决的必验缺口保持开放。
- AC-05 · merge · 复核冻结版本与受影响验证集。合入后核对报告、规范影响、交接、归档及本案材料和专树清理。

## 8. 执行步骤

复用独立 auto-notes 开发检出，按产品仓规则维护唯一写入点，不在 AutoOS 组合子模块开发。材料登记到 `~/autostack/plan-artifacts/plan-010/auto-notes/`，按机器和轮次隔离，原始日志不入库。禁止在树内建链接，清理前按仓规做归属与守卫检查。

- [ ] T-01 · work · 核 §4 前置，核 pin 与两条数据路径。 V-01，AC-01。
- [ ] T-02 · work · 接 T-01，提供可打包的源及服务清单，复测编辑搜索。 V-02，AC-02。
- [ ] T-03 · work · 接 T-02，复核写入竞争与拒写恢复。 V-02、03，AC-02、03。
- [ ] T-04 · work · 接 T-03 和 §4 现场条件，执行安装态四格与端点回收。 V-04，AC-03。
- [ ] T-05 · review · 接全部 work，独立核 §7，记录于 `docs/reviews/plan-010.md`。AC-04。
- [ ] T-06 · merge · 接 T-05，在冻结提交验证并交 `docs/reports/plan-010.md`，更新排期引用，归档和守卫清理。AC-05。

## 9. 复审记录

2026-12-20 · stage: new · r1 · outcome: pass · 仅完成规划。next: work，待执行授权。§1～8 以获准时本文件的 Git 版本为准。未开工，V-01～04 未执行。

## 10. 待澄清事项

由 Notes 和 OS 负责人按实际采用提交决定需重验的功能。缺真实输入法或资源服务时保留对应项。
