# AI 智能体架构与安全实战 · 1 天 Demo

对应讲义：[`doc/we-know-ai-agent-arch-security-1day.md`](../../doc/we-know-ai-agent-arch-security-1day.md)

## 环境

- Linux（或兼容 POSIX）
- Python 3.10+
- **必填**环境变量 `API_KEY`（OpenAI 兼容网关）
- 默认：`API_BASE=https://gateway.jingyuan.ai/v1`，`MODEL=DeepSeek-V4.1-Flash`

```bash
# 探活
curl https://gateway.jingyuan.ai/v1/chat/completions \
  -H "Authorization: Bearer $API_KEY" \
  --json '{"model":"DeepSeek-V4.1-Flash","messages":[{"role":"user","content":"你好"}]}'

cd demo/ai-agent-arch-security-1day
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
chmod +x scripts/smoke_all.sh
./scripts/smoke_all.sh
```

不提供 `--mock`；缺少 `API_KEY` 时脚本直接失败。

## 各节入口

| 节 | 命令                                                               |
| -- | ------------------------------------------------------------------ |
| 1  | `python s01_traditional_vs_agent/run.py --alarm ALM-20260301-0001` |
| 2  | `python s02_pattern_map/run.py`                                    |
| 3  | `python s03_agent_loop/run.py --max-turns 8`                       |
| 4  | `python s04_pricing_abc/run.py --alarm ALM-20260301-0001`          |
| 5  | `python s05_attack_surface/run.py`                                 |
| 6  | `python s06_runtime_harden/run.py`                                 |
| 7  | `python s07_coding_gate/run.py`                                    |

样例输出见 `expected/`（由 `smoke_all.sh` 生成）。
