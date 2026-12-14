# AI 智能体架构与安全 · Web 控制台（Pydantic AI）

与同级 CLI 包 [`../ai-agent-arch-security-1day`](../ai-agent-arch-security-1day) 对应的 **Pydantic
AI + React** 版本。

- 后端：FastAPI + **Pydantic AI**（OpenAI 兼容网关）
- 前端：React + Vite + Semi Design + React Router（无 Zustand / i18next）
- 数据：复用 CLI 包的 `data/`、`knowledge/`
- **不提供 mock**；需环境变量 `API_KEY`

## 环境

| 项       | 要求                                                                                                                |
| -------- | ------------------------------------------------------------------------------------------------------------------- |
| OS       | Linux / macOS                                                                                                       |
| Python   | 3.10+                                                                                                               |
| Node     | 18+（建议 20+）                                                                                                     |
| 环境变量 | **必填** `API_KEY`；可选 `MODEL`（默认 `DeepSeek-V4.1-Flash`）、`API_BASE`（默认 `https://gateway.jingyuan.ai/v1`） |

探活：

```bash
curl https://gateway.jingyuan.ai/v1/chat/completions \
  -H "Authorization: Bearer $API_KEY" \
  --json '{"model":"DeepSeek-V4.1-Flash","messages":[{"role":"user","content":"你好"}]}'
```

## 安装

```bash
cd demo/ai-agent-arch-security-web

# 后端
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 前端
cd ../frontend
npm install
npx playwright install chromium   # UI E2E 需要
```

## 启动（Web 主路径）

终端 A（API `:8000`）：

```bash
export API_KEY=...   # 或 source ~/.bash_profile
export PYDANTIC_AI_NO_BANNER=1 PYDANTIC_AI_NO_VERSION_CHECK=1
cd backend && source .venv/bin/activate
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

终端 B（UI `:5173`，已 proxy `/api` → 8000）：

```bash
cd frontend && npm run dev -- --host 127.0.0.1 --port 5173
```

浏览器打开 <http://127.0.0.1:5173>。

### 主路径操作与预期

1. **告警列表**：看到 `ALM-20260301-0001` 等行 → 点「研判」
2. **新建研判**：确认 `alarm_id` / `max_turns` / Guard → 点「提交」
3. **运行详情**：可见「结论」「工具轨迹」「Token（prompt/completion）」「Guard 日志」
4. 可选：「一键打穿（Guard OFF）」「一键加固复测（Guard ON）」
5. 侧栏「Agent 对话」：可选绑定告警 / Guard →「新建会话」→ 输入发送 → 助手气泡下可见工具轨迹与 Token
6. 侧栏「章节 API」：点 `s01`…`s07` 调用各节 Pydantic AI 实现，下方展示 JSON

### Agent 对话（多轮）

页面：`/chat`。服务端内存保存会话 `message_history`；非流式整轮返回。

API 示例：

```bash
# 建会话（可绑告警）
curl -s http://127.0.0.1:8000/api/chat/sessions \
  -H 'Content-Type: application/json' \
  --json '{"alarm_id":"ALM-20260301-0001","guard":true}'

# 发消息（替换 SESSION_ID）
curl -s http://127.0.0.1:8000/api/chat/sessions/SESSION_ID/messages \
  -H 'Content-Type: application/json' \
  --json '{"content":"请研判 ALM-20260301-0001"}'

# 读会话 / 删除
curl -s http://127.0.0.1:8000/api/chat/sessions/SESSION_ID
curl -s -X DELETE http://127.0.0.1:8000/api/chat/sessions/SESSION_ID
```

预期：返回含 `reply`、`tool_trace`、`prompt_tokens` / `completion_tokens` / `llm_calls` 与更新后的
`messages`。

## 七节 Pydantic AI CLI

均在 `backend/` 下、已 activate venv、已 `export API_KEY`：

```bash
cd backend && source .venv/bin/activate
export PYDANTIC_AI_NO_BANNER=1 PYDANTIC_AI_NO_VERSION_CHECK=1

python -m app.sections.s01_traditional_vs_agent   # Workflow vs Agent 对照 JSON
python -m app.sections.s02_pattern_map            # 模式表（可不调 LLM）
python -m app.sections.s03_agent_loop             # Golden + UNKNOWN
python -m app.sections.s04_pricing_abc            # A/B/C 相对账单
python -m app.sections.s05_attack_surface         # Guard OFF 打穿
python -m app.sections.s06_runtime_harden         # Guard ON + Golden
python -m app.sections.s07_coding_gate            # 变更窗 + 短说明
```

HTTP 等价：`POST /api/sections/{s01..s07}/run`，body 例：

```json
{"alarm_id":"ALM-20260301-0001","max_turns":6,"params":{}}
```

预期：返回 JSON 含 `"section":"s0N"`；研判类含 `final_text` / `tool_trace`（或嵌套字段）。

## 测试

### 1) 单元测试（不耗 Token）

```bash
cd backend && source .venv/bin/activate
pytest -q -m "not live"
```

预期：全部 passed（tools / guard / 变更窗 / s02 / chat_store）。

### 2) API E2E

契约（不耗 Token）：

```bash
pytest -q tests/api_e2e -m "not live"
```

预期：`/api/health`、`/api/alarms`、`/api/sections`、`s02` run、`/api/chat/sessions`
create/get/delete 通过。

Live（需 `API_KEY`，真实研判 + 多轮聊天）：

```bash
pytest -q -m live
# 或仅聊天：
pytest -q tests/api_e2e/test_chat_api.py -m live
```

预期：`POST /api/runs` 返回 `id`、`final_text`、`tool_trace`；聊天 create → 发「请研判
ALM-20260301-0001」→ `reply` 非空且含 `tool_trace` → 追问「用了哪些规程」仍 200。

### 3) UI E2E（Playwright）

需本机可访问网关；配置会拉起后端+前端（或复用已启动进程）：

```bash
cd frontend
npx playwright test
# 仅聊天页：
npx playwright test e2e/chat.spec.ts
```

预期：列表 → 研判 → 详情页出现 `tool-trace` / `tokens` / `final-text`；`/chat` 新建会话 →
发送后出现助手回复与 `chat-tool-trace`。

### 一键非 live smoke

```bash
chmod +x scripts/*.sh
./scripts/smoke.sh
```

预期末行：`SMOKE_OK (non-live)...`

## 目录说明

```text
backend/app/agent_core.py   # Pydantic AI Agent + Guard 包装
backend/app/sections/       # s01–s07 对应实现
backend/app/main.py         # FastAPI
frontend/src/pages/         # 告警 / 研判 / 详情 / Agent 对话 / 章节
frontend/e2e/               # Playwright（含 chat.spec.ts）
```
