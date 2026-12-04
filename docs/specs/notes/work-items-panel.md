# Spec：AutoNotes 嵌入式行动项面板消费面（TODO-006 SD-02）

> 状态：canonical（由 [TODO-006](../../../../auto-todo/docs/plans/archived/006-work-items-featurepack.md) 交付与归档；`auto-todo` 交付 `35104d4eb2d87c05b4ac19f91f3c7e4eaaf43c2e` / 复审 `85c0a98d4aa971795b868b09d937010d62a54cd3`，组件 `workitemsfp 0.1.0`，服务契约 `work-items.fpack/1`）。
> 更新：2026-12-04 · 关联服务规范：[work-items-featurepack.md](../../../../auto-todo/docs/specs/todo/work-items-featurepack.md)。

## 1. 消费接线与受管发现

- 构建期 UI 依赖：`pac.at` 声明 `dep workitemsfp { path: "../auto-todo/src/front/components" }`；`src/front/app.at` 导入 `FpWorkItemsPanel, FpWorkItemRow` 并在顶栏提供「行动项」开关（`WiTogglePanel`）。
- 后端受管代理（`src/back/work_items_proxy.at` + `src/back/api.at`）：
  - 地址解析优先级：`013_TODO_DAEMON` → `WORK_ITEMS_DAEMON` → `http://127.0.0.1:17815`。
  - 严格本机回环校验：仅允许 `http://127.0.0.1:<port>`，非回环地址拒绝并返回 `service_address_invalid`（不发外联请求）。
  - 凭据读取：`WORK_ITEMS_FP_CRED` 仅在服务端环境变量读取，不落盘、不透传前端。
  - 调用前探针：经 `http.post_bearer`（`#[api]` 异步端点上下文）探测 `POST /api/fp/v1/health`，核验 `status == "ok"` 且 `interface == "work-items.fpack/1"`；断线返回 `service_unreachable`，版本不符返回 `service_mismatch`。
- 代理端点（`POST`）：
  - `/api/fp/todo/query`
  - `/api/fp/todo/create`
  - `/api/fp/todo/link`
  - `/api/fp/todo/set-done`
  - `/api/fp/todo/open-target`

## 2. 上下文作用域、草稿保留与非侵入编辑

- 作用域绑定：代理按当前活动笔记整数 ID 经 `repository.repo_get_by_legacy(note_id)` 解析为规范文档键 `note:<note_id>`（如 `note:n-1`），并携带当前笔记标题作为 `ref_title`。
- 失败保留草稿与幂等重试：
  - 提交创建时由 `NotesStore` 持有稳定 `wi_draft_title` 与 `wi_op_id`；若请求失败（如 `permission_denied`、`service_unreachable`），保留草稿输入与原 `wi_op_id` 并在面板展示错误与「重试」按钮。
  - 点击「重试」（`WiRetry`）使用同一 `wi_op_id` 重发，成功后清空草稿与错误并刷新列表。
- 关闭不干扰正文：点击「关闭」（`WiClose`）仅收起面板，不改动或阻断原笔记正文编辑与保存；「打开 AutoTodo」（`WiOpenTodo`）校验服务就绪并返回目标地址与当前 `scope` 提示。
- 跨端回读：同一工作项在 AutoNotes 面板与 AutoTodo 工作台共用同一整数 `#id`、完成状态与 `note:<id>` 来源标识；在工作台修改状态后重开面板即可读回最新状态。
