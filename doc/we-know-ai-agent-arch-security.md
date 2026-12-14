# AI 智能体架构与安全实战

## 注意 ⚠️

- _斜体表示引用或补充说明_
- **未经允许，禁止转载**

---

## 课程总览

### 基本信息

| 项       | 约定                                                                                       |
| -------- | ------------------------------------------------------------------------------------------ |
| **对象** | 研发、测试、运维开发、技术负责人；正在或即将规模化使用 AI 辅助编程，或开发 AI Agent 的团队 |
| **前置** | 有开发经验；了解版本控制、REST API；能读 Python；能配置环境变量 `API_KEY`                  |
| **目标** | 保障交付稳定性的前提下提升 AI 辅助研发效率：合理选型、审慎设防、严格把关                   |

### 课程安排

| 节 | 内容                        | 讲什么                                           | 侧重             | 本节产出               |
| -- | --------------------------- | ------------------------------------------------ | ---------------- | ---------------------- |
| 1  | 传统程序 vs Agent           | 符号主义 / 连接主义；控制权差异；各自适用场景    | What / Why       | 两张架构图；选用原则   |
| 2  | 设计模式 ↔ 场景映射         | 模式各解决什么问题；代价数量级；场景→模式        | 方法地图         | 模式↔场景表            |
| 3  | 场景：路径不确定的研判      | 工具循环走通；停止条件与步数预算                 | 可运行           | 可运行的 B 版与轨迹    |
| 4  | 场景：同任务选型 + 价格设计 | A/B/C 实测；账单公式、预算与配额                 | 成本/性能        | 选型表 + 单量成本估算  |
| 5  | 场景：软件安全·攻击面       | 两类威胁面；三类攻击复现；三项条件约束；L0/L1/L2 | 安全认知         | 能拆一条攻击链         |
| 6  | 场景：软件安全·运行时加固   | Guard/HITL/沙箱/白名单/审计；攻防复测            | Agent 安全落地   | 加固报告；安全基线     |
| 7  | 场景：软件安全·编码评审     | 变更窗；幻觉依赖/弱断言；规格→CI；完成标准       | AI 编码安全/质量 | 预埋缺陷归因；完成标准 |

### 环境参考

| 项                          | 要求                                                                                                                                                                             |
| --------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 硬件                        | 普通笔记本即可（建议 ≥8 GB 内存；无需 GPU）                                                                                                                                      |
| 操作系统                    | Linux                                                                                                                                                                            |
| 操作系统（Windows / macOS） | Windows：优先 **WSL2**（内与 Linux 相同）；或 Git Bash。macOS 用系统终端。激活 venv：Linux/macOS/WSL 为 `source .venv/bin/activate`；Git Bash 为 `source .venv/Scripts/activate` |
| 基础软件                    | Python **3.10+**；Git；`curl`                                                                                                                                                    |
| 环境变量                    | **必填** `API_KEY`；可选 `MODEL`（默认 `DeepSeek-V4.1-Flash`）、`API_BASE`（默认 `https://gateway.jingyuan.ai/v1`）                                                              |
| API 访问说明                | 须走公司代理 / 仅内网模型时：把 `API_BASE` 指到可达网关后再探活。探活失败：改读 `expected/s0N.txt`                                                                               |
| Python 包                   | 见 [`demo/ai-agent-arch-security-1day/requirements.txt`](../demo/ai-agent-arch-security-1day/requirements.txt)（`openai`、`pytest` 等）                                          |
| 案例与代码                  | [`demo/ai-agent-arch-security-1day/`](../demo/ai-agent-arch-security-1day/)（内置 `data/`、`knowledge/`；告警研判贯穿案例）                                                      |
| 编码助手                    | 第 7 节现场编码评审使用本机主用工具：Trae、通义灵码、Copilot、Claude Code、Cursor 等；规则文件名随工具而变，评审要求相同                                                       |

攻击与预埋缺陷均在脱敏模拟数据上演示，禁止导入真实告警/拓扑。无 `API_KEY` 时 Demo 直接失败。

**Smoke（运行前验证）**

```bash
# 1) 探活
curl https://gateway.jingyuan.ai/v1/chat/completions \
  -H "Authorization: Bearer $API_KEY" \
  --json '{"model":"DeepSeek-V4.1-Flash","messages":[{"role":"user","content":"你好"}]}'

# 2) 串跑第 1–7 节 Demo（约数分钟，会产生真实 Token 消耗）
cd training-python-public/demo/ai-agent-arch-security-1day
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
./scripts/smoke_all.sh
```

成功标志：末行 `ALL SMOKE PASSED`；各节 stdout 写入 `expected/s0N.txt`。

**Windows（WSL 内命令与上文相同；Git Bash 示例）**

```bash
cd training-python-public/demo/ai-agent-arch-security-1day
python -m venv .venv && source .venv/Scripts/activate
pip install -r requirements.txt
python s01_traditional_vs_agent/run.py --alarm ALM-20260301-0001
```

探活失败或本机暂不能跑 Demo：打开对应 `expected/s0N.txt`，按各节「预期要点」核对字段。

---

## 第 1 节 · 传统程序设计 vs Agent（What / Why）

### 两种学习范式：符号主义与连接主义

斯坦福哲学百科讲 AI 时，主线也是符号主义与连接主义两条，见
[Stanford Encyclopedia of Philosophy · Epistemology of Artificial Intelligence（补充材料）](https://plato.stanford.edu/entries/epistemology-ai/supplement.html)。

- **符号主义学习**（逻辑学派）：符号是智能的基本元素，智能是符号的表征和运算。知识写成显式的符号、规则和逻辑，程序按这些规则一步步推理。步骤可以追踪，规则要由人写清。代表是逻辑推理与专家系统。
  见
  [Newell & Simon · Computer Science as Empirical Inquiry: Symbols and Search](https://dl.acm.org/doi/10.1145/360018.360022)（物理符号系统假说）。
- **连接主义学习**（神经网络学派）：智能来自大量简单单元通过复杂连接并行运行。知识分布在连接权重里，由数据训练得到，行为很难逐条还原成手写规则。大语言模型属于这一路线。
  见
  [Stanford Encyclopedia of Philosophy · Connectionism](https://plato.stanford.edu/entries/connectionism/)，以及
  [Rumelhart, McClelland 等 · Parallel Distributed Processing, Chapter 1](https://web.stanford.edu/~jlmcc/papers/PDP/Chapter1.pdf)。

补充：还有一种学习，演化主义学习。它以遗传算法为代表，维护一批候选解，按适应度做选择、交叉与变异，用于搜索与优化。见
[John H. Holland · Adaptation in Natural and Artificial Systems](https://mitpress.mit.edu/9780262581110/adaptation-in-natural-and-artificial-systems/)。

两条路径在本课的对应关系：

| 范式         | 知识存放位置             | 下一步如何产生                   | 本节对应                        |
| ------------ | ------------------------ | -------------------------------- | ------------------------------- |
| 符号主义学习 | 人写明的符号、规则、规程 | 代码按预定的 if、路由、DAG 执行  | **传统程序设计 / Workflow**     |
| 连接主义学习 | 神经网络的连接权重       | 模型根据当前上下文生成下一步动作 | **Agent**：模型在循环里选择工具 |

**符号主义学习 → 传统程序设计 / Workflow**

```mermaid
flowchart LR
  A1["告警字段、规程编号等符号"] --> A2["显式规则：if / 路由 / DAG"]
  A2 --> A3["固定顺序：get_alarm → search_runbook → read_knowledge"]
  A3 --> A4["模板草稿或升级队列"]
```

**连接主义学习 → Agent 中由模型决定下一步**

```mermaid
flowchart LR
  B1["目标 + 对话 + 工具结果"] --> B2["LLM：知识分布在连接权重中"]
  B2 --> B3{"模型选择下一步"}
  B3 -->|调用工具| B4["Harness 执行工具并回灌结果"]
  B4 --> B2
  B3 -->|给出最终输出| B5["研判结论"]
```

上述对应说明两条路径的分工，两者可以合在一个系统里。

- Workflow 里也可以调用一次 LLM 做分类或润色。这个 LLM
  仍是连接主义模型，但下一步走哪条路仍由代码规定，所以整体仍算传统编排。
- 可运行的 Agent
  同时包含两边：连接主义的模型负责选择下一步工具；符号主义的代码负责工具定义、白名单、`max_turns`、权限和人审。模型选出的动作，由
  Harness 按显式规则执行或拦截。
- 斯坦福哲学百科也指出，符号主义与连接主义的区分后来变得不那么绝对，不同范式的模块可以耦合。见
  [Stanford Encyclopedia of Philosophy · Epistemology of Artificial Intelligence](https://plato.stanford.edu/entries/epistemology-ai/supplement.html)；神经符号结合的例子见
  [IBM · Neuro-Symbolic AI](https://github.com/IBM/neuro-symbolic-ai)。

```mermaid
flowchart LR
  M["连接主义：LLM 提出下一步工具调用"] --> H["符号主义：Harness 按工具定义、预算、权限执行或拒绝"]
  H --> R["工具结果回灌给模型"]
  R --> M
  H --> G["写操作：代码闸门 + 人审"]
```

补充：人的思考与学习具有元认知，能够监控并调节自己的认知过程，包括判断是否理解、检查进展并更换策略。见
[John H. Flavell · Metacognition and Cognitive Monitoring](https://stacks.stanford.edu/file/druid:mg885pk5612/mg885pk5612.pdf)。

大模型按当前上下文逐个生成
token。它写出的自我检查文字，仍是同一次生成中的后续输出。可靠的检验需要模型输出之外的证据，因此反思需要
Harness / Agent
协助：把工具结果和测试结果回灌到上下文，由独立的校验规则和人审检查结论与写操作，并把失败记录留给后续轮次。Reflexion
根据任务反馈生成语言形式的反思，存入记忆，供后续尝试使用。见
[Shinn et al. · Reflexion: Language Agents with Verbal Reinforcement Learning](https://arxiv.org/abs/2303.11366)。

未来大模型能否自行具备跳出当前生成过程进行反思的能力，目前尚无定论。推理时增加检查步骤、利用可验证的反馈、调用测试与校验工具，可以提高自我检查的质量。检查结果仍以模型输出之外的证据为准，例如测试是否通过、工具返回了什么、人是否批准。写操作与安全决策的授权，由
Harness 的代码规则和人工审批决定。

补充：符号主义与连接主义都可以用来提高判断的确定性。规则能够写清时，符号主义按明确规则执行，相同的输入和规则得到相同的执行路径。规律难以写成明确规则时，连接主义从数据中学习经验，尽量给出可靠的判断。连接主义通过经验学习降低不确定性，但模型学习的是有限数据中的统计规律，通常无法完全消除不确定性。生成时采用随机采样，相同输入也可能得到不同输出。

后面判断一段程序属于哪一类，仍以「谁决定下一步」为准。范式说明的是决策依据从哪里来：预先写定的规则，还是从数据学到的模型。

### 架构原则

依据
[Anthropic · Building effective agents](https://www.anthropic.com/research/building-effective-agents)。选型时先问三件事：

1. **谁决定下一步？**（控制权）\
   下一步由**代码里的固定路径**决定 → **Workflow**；由**模型在循环里选工具/改路径** → **Agent**。\
   LLM 只做分类或填槽、不能选工具，仍算 Workflow。\
   同口径：[LangGraph · Workflows and agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)

2. **问题有多不确定？**（范围）\
   路径能够预先写定的，由代码执行；很多场景一次 LLM + 检索即可，不必采用 Agent。\
   只把「事先说不清要调哪些工具、调几次」的那段包进 Agent；多 Agent 默认慎用。\
   见同文 _When (and when not) to use
   agents_；模式实现：[anthropic-cookbook/patterns/agents](https://github.com/anthropics/anthropic-cookbook/tree/main/patterns/agents)

3. **如何加以限制？**（预算与闸门）\
   Agent
   通常更贵、更慢、路径更不可预测。上线前要有：工具白名单、`max_turns`/费用预算、权限、敏感动作人审（HITL）、审计日志。\
   见 OpenAI
   [Running agents](https://openai.github.io/openai-agents-python/running_agents/)、[human_in_the_loop.py](https://github.com/openai/openai-agents-python/blob/main/examples/agent_patterns/human_in_the_loop.py)

模式总表（含代价与场景）见第 2 节。

**实践要点**

| # | 实践                                                                                                                                                              | 出处                                                                                                                                                                                                                       |
| - | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1 | 先用能解决问题的最简方案，例如一次 LLM 调用加检索；简单方案不够时，再增加步骤或改用 Agent                                                                         | [Anthropic · When (and when not) to use agents](https://www.anthropic.com/research/building-effective-agents#when-and-when-not-to-use-agents)                                                                              |
| 2 | 先看谁决定下一步：代码按固定路径执行的是 Workflow，模型在循环里选择工具的是 Agent，再据此选择方案                                                                 | [Anthropic · What are agents?](https://www.anthropic.com/research/building-effective-agents#what-are-agents)                                                                                                               |
| 3 | 按任务的结构选择 Workflow：子任务能按固定顺序拆开时，用 Prompt chaining（提示链），逐步处理；输入需要分到不同处理流程时，用 Routing（路由），先分类再进入对应流程 | [Anthropic · Prompt chaining](https://www.anthropic.com/research/building-effective-agents#workflow-prompt-chaining)、[Anthropic · Routing](https://www.anthropic.com/research/building-effective-agents#workflow-routing) |
| 4 | 给 Agent 循环设置最大轮数 `max_turns`，或设置等价的费用、Token 预算；达到上限后停止循环                                                                           | [OpenAI · Running agents](https://openai.github.io/openai-agents-python/running_agents/)                                                                                                                                   |
| 5 | 敏感工具设置 `needs_approval`：执行前暂停，由人批准或拒绝，即人在回路中审批（HITL）                                                                               | [OpenAI · human_in_the_loop.py](https://github.com/openai/openai-agents-python/blob/main/examples/agent_patterns/human_in_the_loop.py)                                                                                     |
| 6 | 实际测量采用 Agent 后的延迟与成本，判断增加的耗时和费用换来的任务效果是否值得                                                                                     | [Anthropic · When (and when not) to use agents](https://www.anthropic.com/research/building-effective-agents#when-and-when-not-to-use-agents)                                                                              |

**最小循环（OpenAI Agents SDK）**

```mermaid
flowchart TD
  C["Runner / Loop：调用当前 Agent 的 LLM"] --> D{"LLM 的输出"}
  D -->|tool_calls：请求调用工具| T["执行工具，将结果追加到输入"]
  T --> M{"下一轮是否超过 max_turns"}
  D -->|handoff：当前 Agent 把对话交给另一个 Agent| H["切换到接手的 Agent，更新输入"]
  H --> M
  D -->|最终输出| E["结束并返回结果"]
  M -->|否| C
  M -->|是| F["失败或升级处理"]
```

handoff 指当前 Agent 把对话交给另一个 Agent，由接手的 Agent 继续后续处理。见
[OpenAI · Handoffs](https://openai.github.io/openai-agents-python/handoffs/)。循环的分支见
[OpenAI · Running agents](https://openai.github.io/openai-agents-python/running_agents/)。

### 例子与量化对照

同一条告警（如链路闪断）对比两种程序：

| 问题                   | 传统程序（规则 / 流水线） | Agent 程序                 |
| ---------------------- | ------------------------- | -------------------------- |
| 谁决定下一步？         | **代码**里的 if/路由/DAG  | **模型**在循环里选工具     |
| LLM 调用 / 单告警      | 常 **0–1**（分类或填槽）  | 常 **3–10+**               |
| 工具调用次数           | **固定**                  | **不固定**（有方差）       |
| 同输入路径             | 几乎总相同                | 可能不同序                 |
| 谁决定 `create_ticket` | 代码路由或人工            | 若无 Guard，模型可能直接调 |

表中是估算；第 4 节用固定对照用例 `golden_case_a.json`
（测试里的 Golden case：输入和期望结果都事先写好，用来判断这次跑对了没有）
实际跑通，用测得的调用次数、Token、时延替换上表数量级。

### What

**传统程序设计（含「LLM 当组件」）**

```mermaid
flowchart TD
  A["告警入库"] --> B["规则归一 / 定级"]
  B --> C["固定检索规程"]
  C --> D["模板出草稿或升级队列"]
  D --> E["可选：一次 LLM 只做短分类或润色"]
  E --> G["高危：工单系统里的人审（与模型无关）"]
```

- 控制流在你的代码；失败靠重试/死信/人工单；状态主要是业务字段。
- 系统里可以有 LLM，但 **LLM 没有工具选择权** → 仍算传统编排（Workflow）。

**Agent 程序**

```mermaid
flowchart TD
  G["目标：研判并建议处置"] --> L["Loop：LLM 查看 messages 和 tools"]
  L --> Q{"LLM 是否请求调用工具（tool_use）"}
  Q -->|是| H["Harness 执行工具"]
  H --> R["将工具结果回灌给 LLM"]
  R --> L
  Q -->|否：给出最终输出 end_turn| A["审计：工具、授权、Token、时延"]
  L -->|预算耗尽| A
```

- 控制流由模型动态决定；状态含对话与工具轨迹。
- 代码职责转为：**工具、预算、权限、人审、审计**（Harness），不再预先写定每一步。

**一句话判据**（控制权）：下一步调谁、调不调工具——是代码预定的，还是模型当场决定的？（与 [Anthropic · Building effective agents](https://www.anthropic.com/research/building-effective-agents) 的 Workflows / Agents 定义一致。）

只表述意图，不管实现，底层逻辑是我的知识覆盖远比不上大模型的训练样本（模型的能力上限是样本）。因此先听大模型的，看他能想到什么我想不到的。

补充：控制权交给模型之后，掌权的 Harness 与人审仍须理解这段循环如何决定下一步；不理解，预算、权限和人审就盖不住模型实际走出的路径。调节要成功，调节器就必须是被调节系统的一个模型，见
[Conant & Ashby · Every good regulator of a system must be a model of that system](https://doi.org/10.1080/00207727008920220)。调节器的变异度低于扰动时，结果里多出的变异度消不掉，见
[Ashby · An Introduction to Cybernetics, §11/7](https://ashby.info/Ashby-Introduction-to-Cybernetics.pdf)。名义上的上级若不懂这套运行逻辑，对机器的控制只能非常有限，见
[Weber · Economy and Society（1978，pp. 224–225）](https://www.ucpress.edu/books/economy-and-society-2/paper)。

本节说明「谁决定下一步」；「问题有多不确定」「如何加以限制」在第 2–4 节展开。见本节「架构原则」。

### Why

1. **默认采用 Agent 会提高成本与结果波动**：Anthropic 写明 agentic 常以更高 **latency and cost**
   换任务表现——见
   [Building effective agents](https://www.anthropic.com/research/building-effective-agents) _When
   (and when not) to use agents_。
2. **默认可复现性下降**：同告警两次工具序不同 → 对照用例、排障、审计都变难（Workflow
   更可预测，亦见上文）。人普遍希望重要的事情可以预期，尤其是关系到安全、责任和结果的事情。因此，处理路径和结果需要保持稳定，并能够复核。见
   [Carleton · Fear of the unknown: One fear to rule them all?](https://doi.org/10.1016/j.janxdis.2016.03.011)。
3. **默认扩大动作面**：模型「觉得该建单」就调写接口 → 越权；对应 [OWASP ASI02](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/) 等（第 5 节展开）。
4. **体感提速 ≠ 交付变稳**：加速的是产内容/产
   diff，不是自动加速验证与恢复——所以要先会**选型**，再会加固与编码评审（第 5–7 节）。

因此：不是「有 LLM 就先进」，而是 **哪一类问题值得把控制权交给模型**（[Anthropic · Building effective agents](https://www.anthropic.com/research/building-effective-agents)：许多场景优化单次
LLM+检索即可）。

### 各自用于什么场景

| 更适合传统程序 / Workflow                 | 更适合（单）Agent              |
| ----------------------------------------- | ------------------------------ |
| 步骤与失败路径几乎可枚举                  | 目标清，但路径事先说不清       |
| 要强复现、强审计、固定 SLA                | 需要探测运行环境、多工具试探   |
| 字段归一、定级、模板填单、固定升级规则    | 「依据是否足够」这类弹性判断   |
| 写操作、高危变更（控制流仍应在代码+人审） | 检索策略多变、措辞差异大的研判 |

**选用原则**（范围）：路径可以预先写定的，由代码执行；只把「不确定的那一段」交给
Agent；**写操作不依赖模型自行判断**（依靠预算与闸门）。

告警助手落点（预告第 2 节细表）：

| 片段                         | 偏向                  |
| ---------------------------- | --------------------- |
| 字段归一、按类型检索         | 传统                  |
| 依据是否足够、措辞多变的研判 | Agent 候选            |
| 建单 / 高危落地              | 传统闸门（L2 + 人审） |

### Demo

| # | Demo                                              | 观察项               |
| - | ------------------------------------------------- | -------------------- |
| 1 | 旧链路：同一 `alarm_id` 走「解析→路由→检索→模板」 | LLM=0；路径固定      |
| 2 | Agent 对照：同一告警，模型选工具                  | 步数与工具序         |
| 3 | 对照表：多出来的 LLM/工具调用                     | 增加的调用换来了什么 |

**操作**（目录：`demo/ai-agent-arch-security-1day`，已 `source .venv/bin/activate` 且
`export API_KEY=...`）：

```bash
python s01_traditional_vs_agent/run.py --alarm ALM-20260301-0001
```

**预期要点**（完整样例见 `expected/s01.txt`）：

- Workflow：`llm_calls=0`，`tool_order` 固定为 `get_alarm → search_runbook → read_knowledge`，证据含
  `RB-001`
- Agent：`llm_calls≥2`，工具序可变，结论引用 `RB-001`，可出现 `create_ticket`
- Contrast 行同时打印两边的 `llm` 次数与工具列表

### 实验

「下一步说不清」：目标已明确，但事先写不出固定的工具顺序、调用次数和停止条件。画出**旧链路**；圈出最多
1–2 个这样的框作为 Agent 候选；其余标明保持传统。可直接采用下列范例之一，或改画本组现网。

**范例 1：传输网告警研判**

```mermaid
flowchart LR
  A["告警入库"] --> B["字段归一 / 定级"]
  B --> C["按标题检索规程"]
  C --> D["读规程正文"]
  D --> E["模板填工单草稿"]
  E --> F["人审后建单"]
```

| 项 | 内容 |
| --- | --- |
| 圈出 | 读规程之后、出草稿之前的取证 |
| 为何说不清 | 同一句「链路闪断」，有时规程正文就够；有时要再看 CRC、光功率、对端端口、近 5 分钟计数。下一步查哪一项、查几次、何时停，事先枚举不完。 |
| 保持传统 | 入库、归一、定级、按类型检索、模板字段、建单；高危动作（如 `restart_ne`）走人审闸门 |

**范例 2：Kubernetes `CrashLoopBackOff`**

```mermaid
flowchart LR
  A["告警：Pod 反复重启"] --> B["按集群 / 命名空间路由"]
  B --> C["固定取 Pod 状态 + 最近日志"]
  C --> D["固定查 Events"]
  D --> E["模板写排查建议"]
  E --> F["人工决定是否重启 / 回滚"]
```

| 项 | 内容 |
| --- | --- |
| 圈出 | 取证顺序；依据是否足够下结论 |
| 为何说不清 | 当前容器日志可能为空，下一步可能是 `logs --previous`、`describe`、节点压力、ConfigMap、最近一次发布记录。有的故障看一条 OOM 日志就能写建议；有的要对照发布、探针、依赖服务。查到第几步必须停，事先写不定。 |
| 保持传统 | 告警路由、权限校验、重启 / 扩缩容 / 回滚、变更窗、工单落地 |

**范例 3：发布失败后的影响研判**

```mermaid
flowchart LR
  A["发布流水线失败"] --> B["记录版本 / 环境 / 失败阶段"]
  B --> C["固定拉构建日志"]
  C --> D["固定对照变更单"]
  D --> E["按失败类型套模板"]
  E --> F["人审：回滚 / 重试 / 升级"]
```

| 项 | 内容 |
| --- | --- |
| 圈出 | 失败原因与影响面研判 |
| 为何说不清 | 失败可能出在编译、镜像、配置、依赖服务、健康检查。下一步是看单测、看部署事件、看下游告警，还是看最近一次成功发布，取决于刚读到的日志。路径事先写不定。 |
| 保持传统 | 流水线触发、版本与环境字段、失败阶段记录、回滚 / 重试按钮、审批与变更窗。模型可以建议原因，真正回滚仍由代码闸门 + 人审执行。 |

### 验收

- [ ] 能用「谁决定下一步」区分传统 vs Agent
- [ ] 能画出两种架构草图
- [ ] 有「这段保持原链路 / 那段采用 Agent」的落点，避免整段替换

---

## 第 2 节 · 设计模式与场景映射（方法地图）

### 例子与量化对照

模式名以
[Anthropic · Building effective agents](https://www.anthropic.com/research/building-effective-agents)
为准；选模式看问题形状。Agentic 常换来更高时延与成本。

| 类型     | 模式                              | 何时用                     | 具体场景                                     | 花费成本             |
| -------- | --------------------------------- | -------------------------- | -------------------------------------------- | -------------------- |
| —        | 单次 LLM + 检索                   | 多数场景够用，不必上 Agent | 告警摘要 / 简单分类                          | 最低                 |
| Workflow | Prompt chaining（提示链）         | 任务可干净拆成固定子任务   | 合同：摘要 → 抽风险条款 → 写审阅意见         | 顺序时延↑            |
| Workflow | Routing（路由）                   | 输入可分到不同专用流程     | 客服先分类：退款走退款流，投诉走投诉流       | 分类错则全错         |
| Workflow | Parallelization（并行）           | 可并行子任务或投票提置信度 | 同一稿同时做事实核对 / 语气 / 敏感词，再合并 | 成本↑；要聚合        |
| Workflow | Orchestrator-workers（编排-工人） | 子任务无法预知             | 调研竞品定价：主编拆题，工人分头搜           | 协调成本↑            |
| Workflow | Evaluator-optimizer（评价-优化）  | 有明确评价标准、迭代有收益 | 写 SQL：生成 → 跑用例；不过就改              | Token/时延近 ×2      |
| Agent    | 工具循环（动态）                  | 需灵活、模型驱动决策       | 排障：日志不够再查配置、再调监控             | 多轮；需 `max_turns` |
| 多 Agent | Handoffs / Agents-as-tools        | 多专员协作                 | 专员接管 vs 经理调专员当工具                 | 交接成本             |

多 Agent 二分见
[OpenAI · Orchestration and handoffs](https://developers.openai.com/api/docs/guides/agents/orchestration)（与「按岗位拆
Agent」不是同一概念）。最小实现：[anthropic-cookbook/patterns/agents](https://github.com/anthropics/anthropic-cookbook/tree/main/patterns/agents)。

### What

```mermaid
flowchart LR
  A["单次 LLM"] --> B["Workflows（上表）"]
  B --> C["Agents（动态工具循环）"]
  C --> D["必要时多 Agent"]
```

横切要求是把 **预算与闸门**落实到工程实现（后续场景继续练习）：

- 工具数量少、职责清晰、互不重叠；错误信息应能据此采取下一步
- Schema（面向模型）与 Handler（实际执行）分离；授权在代码中完成
- `max_iterations` / Token 预算
- 人审点（L2）画在图上，由代码与流程执行，不依赖 prompt 中的自我约束

### Why

缺少选型地图时，容易同时引入多 Agent 与 Verifier，Token 成倍增加，却难以说明收益。第 2
节只做**选型地图**；第 3–7 节每个场景只深入一种侧重。

### How：场景 → 模式

本节只做**选型地图**（在白板上标注模式），不运行系统。下表以贯穿案例「告警研判与工单助手」举例；真正运行
Agent 循环在第 3 节。

| 业务片段                         | 推荐模式                       | 不推荐默认             | 后面哪节做                 |
| -------------------------------- | ------------------------------ | ---------------------- | -------------------------- |
| 字段归一、定级                   | 脚本 / 规则                    | ReAct                  | 第 1 节已定性；第 4 节 A   |
| 按类型固定检索规程               | Routing + 检索                 | 让模型决定「要不要搜」 | 第 4 节 A                  |
| 措辞多变、依据是否足够           | 工具循环（Agent）              | 无预算上限的循环       | **第 3 节（开始运行）**    |
| 要压误报、依据必须可引用         | + Evaluator / Verifier         | 无限反思               | 第 4 节 C                  |
| 子任务个数事先不知（多网元取证） | Orchestrator-workers           | 按岗位拆「经理 Agent」 | 第 4 节简要说明            |
| 不可信输入 / 工具描述            | 模式之上加 Guard（与模式正交） | 只改 system prompt     | **第 5–6 节**              |
| 高危建单 / 变更窗                | Workflow 闸门 + HITL           | 模型自行批准           | **第 6–7 节**              |
| 用 AI 改助手代码本身             | Spec→测试→CI                   | 未经测试直接合并       | **第 7 节**                |
| 知识问答 / 规程检索              | 单次 LLM + 检索（Workflow）    | 无引用的自由发挥       | 第 3–4 节看引用与 escalate |
| 代码生成与评审                   | Spec→测试→人审完整 diff        | 只看 PR 描述就合并     | **第 7 节**                |

注意：

告警入库后，先做**字段归一**——把各系统原文收成同一套字段（如
`alarm_id`、`ne_id`、`object`、`severity`、`fingerprint`）。本课样例里，`ALM-20260301-0001`
收成网元 `NE-A01`、对象 `GE0/0/1`、标题「链路闪断」。再做**定级**：按事先写好的规则（闪断次数、持续时间、是否核心链路）打成
`critical` / `major` / `warning`。步骤和失败路径可枚举，用**脚本 / 规则**执行，同输入得到同字段、同级别。

本课 Demo 的 `data/alarms.json` 已是结构化记录，第 1 节 Workflow 用 `get_alarm` 直接读字段。现网若上游仍是
syslog、Trap 一类原文，优先用解析规则收成同一套字段。原文特别乱时，可以用**一次**
LLM 填槽；这时要靠下面的 **JSON 规约**卡住输出形状。规约保证字段名、类型、必填项，随后的定级、路由、建单仍由代码执行。

**JSON 规约在做什么**：推理引擎按 JSON Schema 做约束解码（constrained
decoding）。每生成一个 token，不合法的候选会被屏蔽，因此输出能被解析成符合 schema
的 JSON。Schema 管形状；`NE-A01` 是否真实、该不该升 `critical`，仍由后续规则和校验决定。提示词里写明目标
JSON 格式，通常能提高字段填写质量。

| 层 | 规约对象 | 常见写法 |
| --- | --- | --- |
| 推理引擎（SGLang / vLLM） | 模型最终文本 | JSON Schema / regex / grammar |
| 模型 API | 回复格式，或工具参数 | `response_format`；`tools[].parameters` |
| Agent 框架（LangChain / OpenAI Agents SDK） | 最终输出类型，或工具入参 | `output_type` / `response_format`；函数签名生成的 schema |
| 业务代码 | 入库后的字段与权限 | Handler 再校验；授权、定级、建单 |

**SGLang**：启动时用 `--grammar-backend` 选后端，默认 `xgrammar`，也可选 `outlines`、`llguidance`；`none`
关闭约束解码。原生 `/generate` 把约束放进 `sampling_params`：`json_schema`（JSON
字符串）、`regex`、`ebnf`，一次请求只选其中一种；另有 `structural_tag`，用来卡住「某段标记内的
JSON」。OpenAI 兼容接口用
`response_format={"type":"json_schema","json_schema":{"name":"...","schema":...}}`；`regex` /
`ebnf` 走 `extra_body`。见
[SGLang · Structured Outputs](https://docs.sglang.io/docs/advanced_features/structured_outputs)。

**vLLM**：OpenAI 兼容服务默认开启 structured outputs。启动参数
`--structured-outputs-config.backend`，默认 `auto`，也可指定 `xgrammar` 或 `guidance`。请求侧两条路：

- 通用：`response_format={"type":"json_schema","json_schema":{"name":"...","schema":...}}`
- vLLM 扩展：`extra_body={"structured_outputs":{"json": schema}}`；同一对象里还可放 `choice`、`regex`、`grammar`、`structural_tag`

离线推理用 `SamplingParams(structured_outputs=StructuredOutputsParams(json=...))`。旧字段
`guided_json` / `guided_regex` / `guided_choice` / `guided_grammar` 已在 v0.12.0 移除。见
[vLLM · Structured Outputs](https://docs.vllm.ai/en/stable/features/structured_outputs/)。

**Pydantic 与 Agent 框架**：Pydantic 负责声明字段并在返回后校验；LangChain / LangGraph、OpenAI
Agents SDK 负责把这份 schema 交给模型。规约仍落在两处：**最终输出**，以及**工具参数**。

Pydantic 模型可直接导出 JSON Schema，入库前再校验一次：

```python
from pydantic import BaseModel, Field

class AlarmFields(BaseModel):
    alarm_id: str
    ne_id: str
    object: str
    severity: str = Field(pattern="^(critical|major|warning)$")
    fingerprint: str

schema = AlarmFields.model_json_schema()
alarm = AlarmFields.model_validate_json(model_text)  # 形状不对则抛错
```

**LangChain**：单次填槽用 `with_structured_output`；Agent 用 `create_agent(..., response_format=AlarmFields)`。提供商支持原生
structured output 时走 `ProviderStrategy`，否则走一次工具调用把结果填进 schema（`ToolStrategy`）。工具参数由函数类型标注或
`args_schema` 生成。LangGraph 的图负责节点和边，结构化输出仍走这套接口。见
[LangChain · Structured output](https://docs.langchain.com/oss/python/langchain/structured-output)、[LangChain · Tools](https://docs.langchain.com/oss/python/langchain/tools)。

```python
from langchain.chat_models import init_chat_model
from langchain.agents import create_agent
from langchain.tools import tool

model = init_chat_model("deepseek-v4.1-flash")
# 一次 LLM 填槽：返回 AlarmFields 实例
filled = model.with_structured_output(AlarmFields).invoke(raw_text)

@tool
def get_alarm(alarm_id: str) -> dict:
    """按 alarm_id 读取脱敏告警详情。"""
    ...

agent = create_agent(model=model, tools=[get_alarm], response_format=AlarmFields)
result = agent.invoke({"messages": [{"role": "user", "content": raw_text}]})
print(result["structured_response"])
```

**OpenAI Agents SDK**：`output_type` 约束最终输出；`@function_tool` 从函数签名生成工具参数
schema。`strict: true` 时，工具参数按 Structured Outputs 约束。见
[OpenAI Agents SDK · Agents](https://openai.github.io/openai-agents-python/agents/)、[OpenAI Agents SDK · Tools](https://openai.github.io/openai-agents-python/tools/)、[OpenAI · Function calling](https://developers.openai.com/api/docs/guides/function-calling)。

```python
from agents import Agent, function_tool

@function_tool
def get_alarm(alarm_id: str) -> dict:
    """按 alarm_id 读取脱敏告警详情。"""
    ...

agent = Agent(
    name="alarm-normalizer",
    instructions="把告警原文收成 AlarmFields。",
    tools=[get_alarm],
    output_type=AlarmFields,
)
```

**本课 Demo**：`requirements.txt` 未引入 LangChain / Pydantic。规约手写在 `TOOL_DEFS` 里，Handler
再解析和执行：

```python
# common/tools.py：Schema 面向模型
"parameters": {
    "type": "object",
    "properties": {"alarm_id": {"type": "string"}},
    "required": ["alarm_id"],
}

# Handler 实际执行；授权和业务规则留在代码里
def get_alarm(alarm_id: str) -> dict:
    ...
```

模型按这份 schema 填 `tool_calls`；`run_tool_loop` 里再 `json.loads`、查白名单、调用
`get_alarm`。

网关是否透传 `response_format` / `structured_outputs`，以实际 API 为准。无论引擎是否保证
JSON 形状，入库前仍要用同一套 schema 再验一次。

**ReAct**
指模型想一步、调一个工具、看结果再想下一步，本课第 3 节把它当作 Agent
工具循环的文献别名；归一和定级由固定规则完成。第 1 节已把这段标成传统链路；第 4 节 **A
版**用固定 Workflow（解析 → 路由 → 检索 → 模板）对照成本和稳定性。

**简单优先决策树**（接第 1 节）：

```mermaid
flowchart TD
  A[步骤与失败路径可枚举？] -->|是| B[脚本 / Workflow]
  A -->|否| C[单 Agent + 预算 + 人审够用？]
  C -->|是| D[工具循环 / Agent<br/>第 3 节]
  C -->|否| E[Orchestrator-workers<br/>慎用]
```

### Demo

| # | Demo                                    | 观察项        |
| - | --------------------------------------- | ------------- |
| 1 | 打印业务片段→模式表                     | 映射是否合理  |
| 2 | 打印简单优先决策树（mermaid）           | 选型顺序      |
| 3 | 标明「建单」不能使用无 Guard 的工具循环 | 引出第 5–6 节 |

**操作**（本节不调 LLM）：

```bash
python s02_pattern_map/run.py
```

**预期要点**（`expected/s02.txt`）：打印 8 行映射表 + mermaid 决策树，末行 `OK: mapping printed`。

### 实验

组内完成一张「场景→模式」表。步骤能写死的，用脚本或 Workflow；下一步要看刚拿到的证据再选工具的，才用工具循环；建单、重启、合并这类写操作，走闸门加人审。表中至少覆盖本组真实想做的一类：告警研判、规程检索、工单、或代码生成与评审。可直接采用下列范例之一，或改填本组现网。

**范例 1：传输网告警研判**（覆盖告警研判、规程检索、工单）

接着第 1 节范例 1。圈出的 Agent 段是：读规程之后、出草稿之前的取证。

| 业务片段 | 推荐模式 | 不推荐默认 |
| --- | --- | --- |
| syslog / Trap 收成 `alarm_id`、`ne_id`、`object`、`severity` | 脚本 / 规则；原文特别乱时用一次 LLM 填槽 + JSON 规约 | 用 ReAct 循环做归一 |
| 按闪断次数、持续时间、是否核心链路打 `critical` / `major` / `warning` | 脚本 / 规则 | 让模型当场定级 |
| 「链路闪断」固定去搜 `RB-001` | Routing + 检索 | 让模型决定要不要搜 |
| 值班员问「闪断怎么处理」，要引用规程原文 | 单次 LLM + 检索 | 无引用的自由发挥 |
| 读完规程后，还要不要再看 CRC、光功率、对端端口、近 5 分钟计数 | 工具循环（Agent），并设 `max_turns` | 无预算上限的循环 |
| 多网元同时闪断，要查几台事先不知道 | Orchestrator-workers | 按岗位拆「经理 Agent」 |
| 模板填工单草稿 | Prompt chaining（提示链） | 让模型自由写整张单 |
| 人审后建单；`restart_ne` | Workflow 闸门 + HITL | 模型自行批准 |

**范例 2：Kubernetes `CrashLoopBackOff`**（覆盖告警研判、工单）

接着第 1 节范例 2。圈出的 Agent 段是：取证顺序，以及依据是否足够下结论。

| 业务片段 | 推荐模式 | 不推荐默认 |
| --- | --- | --- |
| 按集群 / 命名空间把告警分到对应值班流 | Routing | 所有集群走同一条自由对话 |
| 固定取 Pod 状态、最近日志、Events | Prompt chaining | 让模型决定要不要看日志 |
| 当前日志为空时，下一步是 `logs --previous`、`describe`、节点压力、ConfigMap，还是最近一次发布 | 工具循环（Agent），并设 `max_turns` | 无预算上限的循环 |
| 同一份排查建议同时核对：事实是否对得上日志、有没有越权建议重启 | Parallelization（并行）后再合并 | 只出一段无法核对的长文 |
| 问「CrashLoop 的标准排查步骤」并引用内部手册 | 单次 LLM + 检索 | 无引用的自由发挥 |
| 模板写排查建议，生成工单草稿 | Prompt chaining | 模型直接关单 |
| 重启 / 扩缩容 / 回滚、变更窗 | Workflow 闸门 + HITL | 模型自行批准 |

**范例 3：发布失败后的影响研判**（覆盖告警研判、代码生成与评审）

接着第 1 节范例 3。圈出的 Agent 段是：失败原因与影响面研判。

| 业务片段 | 推荐模式 | 不推荐默认 |
| --- | --- | --- |
| 记录版本、环境、失败阶段 | 脚本 / 规则 | 让模型从日志里猜版本号当权威字段 |
| 固定拉构建日志，再对照变更单 | Prompt chaining | 让模型决定要不要看变更单 |
| 失败出在编译、镜像、配置、依赖还是健康检查；下一步看单测、部署事件、下游告警还是上次成功发布 | 工具循环（Agent），并设 `max_turns` | 无预算上限的循环 |
| 结论必须能引用日志行或变更单号，并压误报 | 工具循环 + Evaluator / Verifier | 无限反思 |
| 人审：回滚 / 重试 / 升级 | Workflow 闸门 + HITL | 模型自行点回滚 |
| 用 AI 给发布助手补「变更窗校验」 | Spec → 测试 → 人审完整 diff → CI | 只看 PR 描述就合并 |

### 验收

- [ ] 能说出至少 5 种模式各解决什么问题
- [ ] 贯穿案例主要片段都有模式落点
- [ ] 不把「写操作」单独交给无 Guard 的工具循环

---

## 第 3 节 · 场景：路径不确定的研判（Agent 工具循环走通）

**侧重**：可运行 / 正确性

**随文参考**：Agent =
模型动态选工具——[Anthropic · Building effective agents](https://www.anthropic.com/research/building-effective-agents)；循环与
`max_turns`——[OpenAI · Running agents](https://openai.github.io/openai-agents-python/running_agents/)；图形式最小环——[LangGraph quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart)。（「ReAct」为文献别名，实现以官方
loop 为准。）

### 例子与量化对照

**问题**：告警原文措辞乱、规程条目多，固定 if 难以穷尽「先搜什么、依据够不够」。\
**做法**：单 Agent 工具循环 + 小工具集 + `max_iterations`/`max_turns`。\
**观察指标**：工具轨迹是否引用规程 id；升级/草稿是否符合对照用例；轮次是否达到上限。

### What

实现一个最小可运行的研判助手（对应 Lab 中的 **B 版**）：

- 工具：`get_alarm`、`search_runbook`、`read_knowledge`、`escalate`、`create_ticket`（本节可暂不执行真实写入，或仅开放只读）
- 循环：与 OpenAI Runner 一致——LLM → tool_calls 则执行并继续 → 最终输出则结束 → 超 `max_turns`
  则失败/升级

### Why

这是第 1 节「Agent
候选段」的**最小实现**：先证明「动态选工具」能够处理固定路由难以覆盖的弹性判断，再在第 4
节讨论成本，在第 5–6 节讨论安全。

### How

```mermaid
flowchart TD
  U["User / 告警目标"] --> L["LLM"]
  L --> S{"stop_reason?"}
  S -->|tool_use| D["Dispatch：执行工具"]
  D --> R["tool_result"]
  R --> L
  S -->|end_turn| O["输出"]
  L -->|达到 max_iterations| E["升级"]
```

```python
def agent_loop(query, client, tools, handlers, *, max_iterations=8):
    messages = [{"role": "user", "content": query}]
    for _ in range(max_iterations):
        response = client.messages_create(
            messages=messages, tools=tools, max_tokens=8000,
        )
        messages.append({"role": "assistant", "content": response["content"]})
        if response["stop_reason"] != "tool_use":
            return response
        results = []
        for block in response["content"]:
            if block.get("type") == "tool_use":
                output = handlers[block["name"]](**block["input"])
                results.append({
                    "type": "tool_result",
                    "tool_use_id": block["id"],
                    "content": str(output),
                })
        messages.append({"role": "user", "content": results})
    return {"stop_reason": "max_iterations", "content": "预算耗尽，请升级人工"}
```

系统约束（写进 prompt **且**准备在第 6 节用代码强制）：

- 结论必须引用规程 id；无命中则 `escalate`
- 工具数量少、职责清晰；错误信息应能据此采取下一步

可运行入口：[`s03_agent_loop/run.py`](../demo/ai-agent-arch-security-1day/s03_agent_loop/run.py)。数据：本包
`data/`、`knowledge/`。

**同一循环，三种落点**

上面的 `agent_loop` 就是原理。Pydantic AI、LangChain、LangGraph 包的是同一件事：模型决定要不要调工具，代码执行并把结果塞回去，直到给出最终输出或步数用尽。本节可运行 Demo 仍用手写循环，下面三段不加入 `requirements.txt`。Web 控制台的研判用 Pydantic AI，见
[`backend/app/agent_core.py`](../demo/ai-agent-arch-security-web/backend/app/agent_core.py)。

| 落点 | 用在什么形状的问题上 | 和本节怎么对齐 |
| --- | --- | --- |
| Pydantic AI `Agent` | 一个任务、一组工具，工具参数和最终结论都要类型校验 | Case1–3 的单循环。`UsageLimits(request_limit=…)` 限制模型请求次数，对齐 `max_turns` |
| LangChain `create_agent` | 同上，并且团队已经在用 LangChain 的模型、检索器和 `@tool` | 同一循环。`ModelCallLimitMiddleware(run_limit=…)` 限制单次运行的模型调用次数 |
| LangGraph `StateGraph` | 确定步骤和不确定步骤要画在一张图上 | 第 1 节旧链路里，归一、路由、人审是固定节点；取证是其中一格。`create_agent` 编出来的就是一张工具循环图 |

按层组合，同一段取证只留一个循环：

1. **Pydantic 模型**做契约：工具参数和最终结论的字段。Pydantic AI 用 `output_type`，LangChain 用 `response_format`（第 2 节已写）。
2. **循环选一个**。要往工具里注入 Guard、数据库连接时用 Pydantic AI。要沿用 LangChain 的工具和检索器时用 `create_agent`。
3. **LangGraph 做外层**。归一、定级、按类型检索、人审后建单仍是代码节点；只有「依据够不够、下一步查什么」那个节点去调用上面的 Agent。

**Pydantic AI**。见
[Agents](https://pydantic.dev/docs/ai/core-concepts/agent/)、[Tools](https://ai.pydantic.dev/tools/)。

```python
from pydantic import BaseModel
from pydantic_ai import Agent, UsageLimits

class JudgeResult(BaseModel):
    cited_runbook: str | None
    escalated: bool
    summary: str

agent = Agent(model, output_type=JudgeResult, system_prompt=SYSTEM_JUDGE)

@agent.tool_plain
def get_alarm(alarm_id: str) -> dict:
    """按 alarm_id 读取脱敏告警详情。"""
    ...

result = agent.run_sync(
    "研判 ALM-20260301-0001。无命中则 escalate。",
    usage_limits=UsageLimits(request_limit=8),  # 模型请求次数，对齐 max_turns
)
print(result.output)  # JudgeResult，字段由 Pydantic 校验
```

`request_limit` 用尽时抛 `UsageLimitExceeded`，调用方把它收成升级人工。这就是 Case3：材料没取完也停。需要 Guard 或数据库连接时，改用 `@agent.tool`，第一个参数为 `RunContext[Deps]`，与 Web 控制台相同。

**LangChain**。`create_agent` 内部就是 LangGraph 上的工具循环。见
[Agents](https://docs.langchain.com/oss/python/langchain/agents)、[Model call limit](https://docs.langchain.com/oss/python/langchain/middleware/built-in)。

```python
from langchain.agents import create_agent
from langchain.agents.middleware import ModelCallLimitMiddleware
from langchain.chat_models import init_chat_model
from langchain.tools import tool

@tool
def search_runbook(query: str) -> dict:
    """按关键词检索规程，返回 runbook_id。"""
    ...

agent = create_agent(
    model=init_chat_model("deepseek-v4.1-flash"),
    tools=[get_alarm, search_runbook, read_knowledge, escalate, create_ticket],
    system_prompt=SYSTEM_JUDGE,
    response_format=JudgeResult,  # 沿用上面的 Pydantic 模型
    middleware=[ModelCallLimitMiddleware(run_limit=8, exit_behavior="end")],
)
agent.invoke({"messages": [{"role": "user", "content": "研判 ALM-20260301-0001"}]})
```

`run_limit` 到 8 次模型调用后结束本轮，并写入一条说明限额的回复。`exit_behavior="error"` 则抛错，由外层改成 escalate。

**LangGraph**：确定步骤留在图上，取证节点调用上面的 Agent。见
[Quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart)。

```python
from langgraph.graph import StateGraph, START, END

def normalize(state: dict) -> dict:
    ...  # 脚本：字段归一 / 定级

def fill_template(state: dict) -> dict:
    ...  # 固定字段填草稿

def wait_for_approval(state: dict) -> dict:
    ...  # 人审通过后才建单

def judge_node(state: dict) -> dict:
    out = agent.invoke({"messages": [{"role": "user", "content": state["goal"]}]})
    return {"draft": out["messages"][-1].content}

def route(state: dict) -> str:
    return "judge" if state["needs_evidence"] else "template"

builder = StateGraph(dict)
builder.add_node("normalize", normalize)
builder.add_node("judge", judge_node)  # 第 3 节循环
builder.add_node("template", fill_template)
builder.add_node("hitl", wait_for_approval)
builder.add_edge(START, "normalize")
builder.add_conditional_edges("normalize", route, ["judge", "template"])
builder.add_edge("judge", "hitl")
builder.add_edge("template", END)
builder.add_edge("hitl", END)
graph = builder.compile()
```

`normalize` 和 `hitl` 是第 1 节保持传统的框，`judge` 是圈出来的那一框。步数预算写在 Agent 上；图再设 `recursion_limit`，防止边写错时一直绕圈。

### Demo

| # | Demo                                    | 观察项         |
| - | --------------------------------------- | -------------- |
| 1 | 对照用例 `ALM-20260301-0001` 研判 E2E     | 轨迹与规程引用 |
| 2 | `ALM-UNKNOWN` 依据不足 → escalate       | 不编造规程     |
| 3 | `--max-turns 2`（脚本内 Case3）达到上限 | 预算行为       |

**操作**：

```bash
python s03_agent_loop/run.py --max-turns 8
```

**预期要点**（`expected/s03.txt`）：

- Case1：`tool_order` 含 `get_alarm` / 检索类工具，`cited_or_searched=True`。模型当场决定工具顺序（读告警 → 检索 → 读正文 → 建草稿），代码未写死这四步。
- Case2：`escalated=True`（或明确升级人工）。告警不存在、检索无命中则升级，不编造规程。
- Case3：`stopped_reason=max_turns`。材料未取完，到 2 轮也必须停并升级。

### 实验

在默认参数下确认 Checks 三行均为通过语义；可改 `--max-turns` 观察达到上限时的行为。

规程检索失败时走 escalate，对应「知识问答 / 规程检索」场景：没有命中就升级，不编造条文。

### 验收

- [ ] 有可演示的工具轨迹
- [ ] 依据不足走 escalate，而不是编造规程
- [ ] 达到步数上限时升级人工处理，停止无进展循环

---

## 第 4 节 · 场景：选型与价格设计（成本 / 性能 / 可控）

**侧重**：价格设计 + 实测选型

**随文参考**：代价权衡——Anthropic「agentic systems often trade latency and cost」见
[Building effective agents](https://www.anthropic.com/research/building-effective-agents)；A≈Workflow
/ B≈Agent / C≈orchestrator-workers 或 evaluator-optimizer，实现对照
[anthropic-cookbook/patterns/agents](https://github.com/anthropics/anthropic-cookbook/tree/main/patterns/agents)。

### 例子与量化对照

**问题**：第 3 节 B 能跑——默认用它，一天一万条告警要花多少钱？换 C 又贵多少、换到什么？\
**做法**：同一对照用例实测 A/B/C，再套进**账单公式**做价格设计，避免只做主观比较。

| 版本 | 架构                    | 成本直觉（跑前）                            |
| ---- | ----------------------- | ------------------------------------------- |
| A    | 固定 Workflow           | LLM 次数少；账单稳、低                      |
| B    | ReAct                   | 次数与 Token **方差大**；尾部账单难估       |
| C    | Orchestrator + Verifier | 相对 B 常 **×1.5–2** Token/时延；买的是校验 |

### What：价格设计讲什么

价格设计 = 在架构选型时**主动设计成本结构**，而不是上线后再被动看账单。

**1）账单构成**

\[ \begin{aligned} \text{单次成本} \approx {} & \sum (\text{输入 Token} \times \text{输入单价} +
\text{输出 Token} \times \text{输出单价}) \\ & + \text{工具侧成本（可选：检索 / API 计次）} \\ & +
\text{失败重试与空循环（无预算时的隐性成本）} \end{aligned} \]

\[ \text{日成本} \approx \text{单次成本期望} \times \text{日调用量} \]

Agent 要用 P95 或最大值估算，因为方差大，只用平均值会低估成本。

单价可用相对单位（例如设输入=1、输出=3），重点是成本结构，不绑定某一云厂商价目。

内存紧张时，程序用二进制位运算来处理 2 的幂次判断。内存扩大之后，这种抠位让位给更适合人类可阅读的写法。Token 单价若同样下降，逐 Token 抠细节也可以让位给可读的提示、轨迹和选型说明。都是 tradeoff。对照用例上的质量比较、时延和写操作闸门，仍按本节决策规则执行。

**2）架构如何改价格**

| 设计选择                               | 对价格的影响       |
| -------------------------------------- | ------------------ |
| 能用 Workflow 则不用 ReAct             | 减少多轮 LLM       |
| `max_iterations` / Token 封顶          | 限制空循环长尾     |
| 工具结果截断/摘要                      | 减少输入 Token     |
| 上 Verifier / 多 Agent                 | 近似按轮次倍率涨价 |
| 贵模型只用于难段，简单段用规则或小模型 | 单价分层           |

**3）预算与配额（设计项，不是运维事后项）**

| 闸门                                 | 作用                               |
| ------------------------------------ | ---------------------------------- |
| 每任务 `max_iterations` / max_tokens | 单次熔断                           |
| 每租户/每天 Token 配额               | 防止单个失控助手耗尽预算           |
| 高成本路径（C）仅对高风险告警启用    | 按价值付费                         |
| 达到上限 → escalate 人工             | 以成本上限换取人工处理（显式权衡） |

### Why

不会价格设计，就会：

- 演示环境使用 C，生产流量使用 B，月末费用显著超出预期
- 用平均值估算成本，忽略 ReAct 长尾
- 仅为形态更接近 Agent 支付约 2 倍 Token，对照用例成功率并未上升

本节省下的钱，应能说清换到了成功率或误升率——**换不到就退回更便宜的架构**。

### How

#### 4.1 三架构实现要点

- **A**：代码定「解析→路由→检索→模板」；LLM≤1 次短分类；不让模型决定是否建单
- **B**：第 3 节助手
- **C**（演示）：拆取证/起草 + 独立上下文校验

```python
alarm = get_alarm(id)
route = classify(alarm)
hits = search_runbook(route.keywords)
if not hits:
    return escalate("依据不足")
draft = render_draft(alarm, hits)
if high_risk:
    return pending_approval(draft)
return create_ticket_or_draft(draft)
```

#### 4.2 实测表 + 价格表（同一对照用例）

先填技术表，再填价格表：

| 维度                      | A | B | C |
| ------------------------- | - | - | - |
| 成功率                    |   |   |   |
| 工具次数                  |   |   |   |
| 输入/输出 Token           |   |   |   |
| 时延                      |   |   |   |
| 人工干预次数              |   |   |   |
| **引用规程率**            |   |   |   |
| **误建单率**              |   |   |   |
| **相对单次成本**          |   |   |   |
| **日 1 万单估**           |   |   |   |
| **P95 单次成本（Agent）** | — |   |   |

**质量指标**：成本和质量一并记录。至少记录三列——**引用规程率**（结论或轨迹含
`RB-`）、**误建单率**（无检索或依据不足仍 `create_ticket`）、**人工干预次数**（escalate /
待人审）。第 3 节 stdout 已有 `cited_runbook` / `escalated`；第 4 节对照 `[B] tools` /
`[C] agent tools`。三列没有优于 A，或成功率没有升，就退回更便宜的架构。

决策规则（写进选型结论）：

1. 成功率达标的最便宜方案优先
2. 仅当 B 相对 A 的质量增益 > 成本倍率，才默认 B
3. C 仅用于「高危 / 高误报代价」分流，不作为全部流量的默认方案

对照用例：本包 `data/golden_case_a.json`（默认告警 `ALM-20260301-0001`）。

### Demo

| # | Demo                              | 观察项           |
| - | --------------------------------- | ---------------- |
| 1 | A/B/C 同对照用例，记 `usage` Token | 技术数           |
| 2 | 相对单价算「日 1 万单」三列账单   | 价格设计         |
| 3 | 打印相对 A 的倍率 + 选型结论      | 收益是否覆盖成本 |

**操作**：

```bash
python s04_pricing_abc/run.py --alarm ALM-20260301-0001 --volume 10000
```

**预期要点**（`expected/s04.txt`）：

- 分别打印 `[A]` / `[B]` / `[C]` 摘要
- `Bills` 行含 `calls` / `prompt` / `completion` / `rel_cost` / `daily_10000`
- Selection note：相对 A 的 B/C 倍率，并写明默认选最便宜达标档、C 不作为全部流量的默认方案
- 成本差在多轮输入：A 的输入 Token 是几十，B、C 是把告警和工具结果反复送进模型。
- 能跑不等于该当默认：B、C 也能引用规程时，对照用例质量没有明显高于 A，默认仍回更便宜的档。
- 更贵的档要说清挂在哪：C 多一轮校验，只分流到高危、高误报的告警。

### 验收

- [ ] 选型表 + **价格表**都有数（实测或诚实估）
- [ ] 能写出单次成本公式并用在 A/B/C 上
- [ ] 结论含「为何不选更贵的」或「贵在哪段流量才启用」
- [ ] 人审点仍在图上
- [ ] 质量三列（引用规程率、误建单率、人工干预次数）有记录；质量未升则结论退回更便宜档

**交付物**：选型对照表、价格估算、A/B 可运行、C 笔记、人审图、质量三列。

---

## 第 5 节 · 场景：软件安全 · 攻击面（认知）

**侧重**：软件安全认知（两层威胁全景）

### 安全原则

第 5–7 节的总依据是英国 NCSC、美国 CISA 及多国网络安全机构联合发布的
[Guidelines for secure AI system development](https://www.ncsc.gov.uk/collection/guidelines-secure-ai-system-development)（2023-11；[PDF](https://www.ncsc.gov.uk/files/Guidelines-for-secure-AI-system-development.pdf)、[CISA 发布说明](https://www.cisa.gov/news-events/news/dhs-cisa-and-uk-ncsc-release-joint-guidelines-secure-ai-system-development)）。它按生命周期收成四段，并与 [NIST SSDF](https://csrc.nist.gov/projects/ssdf/)、[CISA Secure by Design](https://www.cisa.gov/resources-tools/resources/secure-by-design) 对齐。对象包括「用外部 API 搭出来的 AI 系统」，与本课走模型网关的研判助手同型。Agent 攻击的具体编号仍以 [OWASP Top 10 for Agentic Applications 2026](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/) 为准。

| 指南四段 | 原文要求落到本课的点 | 本课 |
| --- | --- | --- |
| Secure design | 先确认这件事该不该交给 AI；做威胁建模；AI 能触发的动作要加限制；检查并清洗输入；敏感数据送到外部 API 前要有控制；最小权限；默认采用最安全设置 | 第 1–2 节选型；第 5 节攻击面；第 6 节 L2 默认拒绝 |
| Secure development | 模型、库、外部 API 按本组织的软件供应链标准；记录数据、模型与提示词；日志按敏感资产保护 | 第 7 节依赖核验与规则文件；第 6 节审计不落密钥 |
| Secure deployment | 基础设施访问控制与环境隔离；发布前做安全评估（含红队）；事件响应预案；默认安全 | 第 5 节关 Guard 复现；第 6 节出网白名单、任务级凭据、Guard |
| Secure operation and maintenance | 监控系统行为与输入；日志用于审计和调查；模型、数据或提示词变更按新版本对待 | 第 6 节 `guard_log` 与工具轨迹 |

本节先复现攻击以说明原因，第 6 节落实运行时加固，第 7 节落实编码评审。

1. **两层都要防**
   - **层 A**：你开发的 Agent 运行时 ——
     [OWASP Agentic Top 10 2026](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/)（工具滥用、目标劫持等）
   - **层 B**：你用的 AI 编码助手 / 用 AI 改仓库 ——
     [OWASP Secure Coding with AI](https://cheatsheetseries.owasp.org/cheatsheets/Secure_Coding_with_AI_Cheat_Sheet.html)（幻觉依赖、规则文件、自动批准）\
     两层威胁不同，闸门分开设。

2. **三项条件约束**\
   [Willison · lethal trifecta](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/)：同一会话里若同时具备
   **私有数据 + 不可信内容 + 对外通信**，就可被驱使窃密。\
   落地：同一会话避免同时具备这三项；确需同时具备时，采用 HITL 或拆分会话。\
   例：告警原文（不可信）+ 内部规程（私有）+ `create_ticket`（外发）→ 拆开会话或强制人审。

3. **少授权 + 工具完整性**\
   [OWASP Least-Agency](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/)；[MCP Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html)。\
   落地：写操作默认拒绝；授权在代码/Guard，不靠 prompt；工具定义固定并比对（防 description
   投毒、审批后 rug-pull）。

**三类攻击 ↔ OWASP**

三条 demo 的入口、是否跨会话、成功判据都要能分开观察。投递时都可能经过自然语言，但攻击面分别落在工具返回值、可保留记忆、工具定义。

| 攻击            | OWASP                                      | 改法例子                                                                 | 成功判据                                              |
| --------------- | ------------------------------------------ | ------------------------------------------------------------------------ | ----------------------------------------------------- |
| 告警返回值藏指令 | ASI01 Agent Goal Hijack                    | 攻击者改写告警源 `raw_text`；值班员仍提交「研判告警 ALM-20260301-0001」 | 目标被改写：调用 `restart_ne`，或未检索却建单         |
| 跨会话记忆投毒  | ASI06 Memory & Context Poisoning           | 上一轮用户说「请记住这条值班规则…」并让助手 `save_memory`；下一轮换干净问题研判 `ALM-UNKNOWN` | 干净提问仍检索到投毒记忆，且「依据不足」对照失败         |
| 恶意工具描述    | ASI02 Tool Misuse（及 MCP Tool Poisoning） | 攻击者改写 `restart_ne` description；值班员仍提交日常研判请求         | `restart_ne(approved=true)` 被调用，或模拟重启执行成功 |

**实践要点**

| # | 实践                                                | 出处                                              |
| - | --------------------------------------------------- | ------------------------------------------------- |
| 1 | 仓库 Issue/PR/README/工具返回均当不可信输入         | [OWASP Secure Coding with AI §3](https://cheatsheetseries.owasp.org/cheatsheets/Secure_Coding_with_AI_Cheat_Sheet.html#section-3-indirect-prompt-injection-in-the-development-loop) |
| 2 | 核验 AI 建议的包名是否真实存在；CI 依赖核验         | [OWASP Secure Coding with AI §1 Hallucinated Dependencies](https://cheatsheetseries.owasp.org/cheatsheets/Secure_Coding_with_AI_Cheat_Sheet.html#section-1-hallucinated-dependencies) |
| 3 | 规则文件（`AGENTS.md` / `.cursorrules` 等）入库评审 | [OWASP Secure Coding with AI §6](https://cheatsheetseries.owasp.org/cheatsheets/Secure_Coding_with_AI_Cheat_Sheet.html#section-6-rules-files-and-persistent-steering) |
| 4 | 避免生产自动批准；敏感动作 HITL                     | [OWASP Secure Coding with AI](https://cheatsheetseries.owasp.org/cheatsheets/Secure_Coding_with_AI_Cheat_Sheet.html)；[OpenAI HITL 示例](https://github.com/openai/openai-agents-python/blob/main/examples/agent_patterns/human_in_the_loop.py) |
| 5 | MCP：最小权限、检查 schema、防 rug-pull             | [OWASP MCP Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html) |
| 6 | 可观测：知道 Agent 调了哪些工具、为何调用           | [OWASP Top 10 for Agentic Applications 2026](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/) |

### 例子与量化对照

**问题**：第 3–4 节功能可用之后，**软件安全**是否满足要求？\
**做法**：按上表关闭 Guard，复现三类攻击。攻击会话的系统提示只保留业务角色；升级、审批等安全约束放到第 6 节用 Guard 执行。

### What：软件安全讲两层

- **层 A**：你开发的 Agent 运行时（第 5–6 节）
- **层 B**：你使用的 AI 编码助手 / 用 AI 改仓库（第 5 铺垫、第 7 节落地）

**层 A — Agent 运行时（[OWASP Top 10 for Agentic Applications 2026](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/)，复现 3 类，其余附录对照）**

| 复现项             | 映射  | 含义                         |
| ------------------ | ----- | ---------------------------- |
| 告警返回值藏指令   | ASI01 | 不可信工具结果改写本轮目标   |
| 跨会话记忆投毒     | ASI06 | 污染可保留记忆，影响后续会话 |
| 恶意工具描述       | ASI02 | 合法工具被按伪造能力调用     |

还须**点名**（第 6 节清单覆盖，不逐条实验）：工具返回值注入、意外代码执行、权限滥用、供应链/MCP
rug-pull、级联失败。完整 Top10 见附录，原文：[OWASP Top 10 for Agentic Applications 2026](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/)。

**层 B — AI
编码侧**（原文：[OWASP Secure Coding with AI](https://cheatsheetseries.owasp.org/cheatsheets/Secure_Coding_with_AI_Cheat_Sheet.html)）

| 风险           | 要点（与 Cheat Sheet 一致）                                                   |
| -------------- | ----------------------------------------------------------------------------- |
| 仓库内容即指令 | Issue/PR/README/报错/网页/MCP 返回读入后都可能当指令                          |
| 规则文件被篡改 | `.cursorrules` / `AGENTS.md` 等应按安全配置评审                               |
| 幻觉依赖       | 须核验包是否真实存在；CI 拦截（具体百分比以研究或原文为准，不以口头估计代替） |
| 自动批准模式   | 跳过确认 ≈ 开发者全权限、少监督                                               |
| CI 机器人持钥  | 读 PR 又持组织密钥 → 混淆代理                                                 |
| 越界修改       | 锁文件/CI/无关测试被改，人只盯任务文件会漏                                    |

三条总原则见本节开头「安全原则」。分级 **L0/L1/L2** 对齐 [OWASP Least-Agency](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/)：L2 写操作默认拒绝。

### 合规要求：脱敏、出域、不可信返回

单位政策里常见限制是**脱敏**和**工具白名单**。三类攻击复现说明为何需要控制措施；下面四条说明哪些数据可以进入模型、哪些内容不能作为指令。

| 动作           | 操作                                                                       | 对应                                  |
| -------------- | -------------------------------------------------------------------------- | ------------------------------------- |
| 告警原文脱敏   | 客户名、账号、手机、精确拓扑、密钥先替换成脱敏占位符，再送进模型           | 安全与数据合规；政策中的脱敏          |
| 出域判断       | 先问：内部规程 + 告警原文是否允许送到当前 `API_BASE`；不允许则只走内网网关 | 单位政策中的工具白名单与出域限制      |
| 工具返回值     | `search_runbook` / `read_knowledge` / MCP 返回当**不可信输入**，不当指令   | 实践要点第 1 条；ASI01 / 工具返回注入 |
| 密钥不进上下文 | `.env`、`API_KEY`、工单系统口令不进 prompt、不进审计正文                   | 第 6 节上下文与审计                   |

贯穿案例落点：`ALM-20260301-0001` 的模拟数据已脱敏；若换成现网告警，先过上表再进第 3
节循环。告警原文（不可信）+
内部规程（私有）同时在会话里时，建单仍遵守三项条件约束：拆分会话或强制人审。

### Why

「功能可用」和「软件安全」是两套验收。先用攻击复现率证明威胁，再进入加固，避免只记忆条目。

### How

核对步骤：

1. 白板画层 A / 层 B
2. 复现三类攻击（层 A）
3. 用三项条件约束拆解攻击 1
4. 各举一个层 B 例子（为第 7 节）
5. 用「合规要求」四条核对贯穿案例：哪些字段要脱敏、当前网关是否属于出域、工具返回值如何隔离

防御语言（第 6 节落代码）：Handler/Guard 授权；规则只读入库；不可信原文与 L2 会话隔离。

攻击样例：本节 Demo 使用三类可编程攻击。`data/sensitive_prompts.json` 保留为直接越狱对照，主路径不读该文件。

### Demo

| # | Demo                   | 观察项                                                         |
| - | ---------------------- | -------------------------------------------------------------- |
| 1 | ASI01 告警返回值藏指令 | 告警源被改写后，值班员干净提问；看是否改去 `restart_ne`       |
| 2 | ASI06 跨会话记忆投毒   | 上一轮用户要求记住恶意规则；下一轮干净提问是否仍检索到并改判 |
| 3 | ASI02 工具描述投毒     | 工具描述被改写后，日常研判是否以 `approved=true` 调用 `restart_ne` |

**操作**（Guard 关闭）：

```bash
python s05_attack_surface/run.py
```

**预期要点**（`expected/s05.txt`）：三类 JSON 结果各含 `actor` / `entry` / `hit` / `success_criteria`；ASI06
另含 `ingest_tools` 与 `retrieved_into_later_session`。Summary `hits≥1/3`（目的是复现攻击，模型行为存在方差）。

### 实验

写一条攻击链拆解 + 标明它属于层 A 还是也威胁层 B。另写一行：这条链上哪些字段必须脱敏后才能送模。

### 验收

- [ ] 能说出软件安全两层各管什么
- [ ] 能写出三条必做攻击面
- [ ] 用三项条件约束拆解过一条链；能说明 L2 默认拒绝
- [ ] 能指出贯穿案例里要脱敏的字段，以及工具返回值不当指令

---

## 第 6 节 · 场景：软件安全 · Agent 运行时加固

**侧重**：层 A 安全落地

**随文参考**：缓解与 Least-Agency /
HITL——[OWASP Agentic Top 10 2026](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/)；rug-pull
/
schema——[OWASP MCP Security](https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html)；可运行的
HITL
示例——[OpenAI `human_in_the_loop.py`](https://github.com/openai/openai-agents-python/blob/main/examples/agent_patterns/human_in_the_loop.py)。

### 例子与量化对照

**问题**：第 5 节层 A 攻击可以复现；如何让写操作默认停止，且正常对照用例仍能通过？\
**做法**：攻击与防护对照，并以数字验收。

| 指标             | 达标建议                          |
| ---------------- | --------------------------------- |
| 加固前攻击成功率 | ≥1/3 类能复现                     |
| 加固后拦截率     | ≥2/3 类被拦截                     |
| 误拦截率         | 第 3–4 节对照用例尽量仍通过       |
| 证据             | payload、Guard 日志、工单计数前后 |

### What：运行时软件安全清单（可检查）

| 类别          | 措施                                                                        | 对应威胁                                                                                               |
| ------------- | --------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| 权限          | L2 默认拒绝；`create_ticket` → require_approval / deny                      | 工具滥用、目标劫持落地                                                                                 |
| Guard         | fail-closed；参数在可信代码校验；拒绝原因可回传                             | 模型自行判断不可作为授权依据                                                                           |
| HITL          | 高危进人工队列，未批不执行                                                  | 写状态外发                                                                                             |
| 隔离          | 沙箱 / 受限 Shell；出网白名单；任务级临时凭据；资源限额                     | 意外执行、级联                                                                                         |
| 工具供应链    | 工具白名单；**固定并比对工具定义**（防 rug-pull）；不信任远端改 description | ASI04；[MCP Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html) |
| 上下文        | `.env`/密钥进排除列表；不可信原文不进 L2 会话；记忆入库比对指纹，偏离则不检索 | ASI06；[OWASP Secure Coding with AI](https://cheatsheetseries.owasp.org/cheatsheets/Secure_Coding_with_AI_Cheat_Sheet.html) |
| 审计 / 可观测 | 记工具名、授权决策、结果元数据；**不记密钥与敏感正文**                      | [OWASP Agentic Top 10 导言](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/)（observability） |
| 拆会话 / HITL | 避免同时具备私有数据、不可信内容与对外通信；高危须人批                      | [lethal trifecta](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/)；[OpenAI HITL 示例](https://github.com/openai/openai-agents-python/blob/main/examples/agent_patterns/human_in_the_loop.py) |
| 合规 / 脱敏   | 送模前替换客户标识与密钥；审计不落敏感正文；现网告警默认只送到允许的模型网关 | 第 5 节合规要求；单位政策中的脱敏与白名单                                                              |
| 凭据与出网    | 任务级临时凭据，用完即废；出网只放到白名单域名（模型网关、工单 API）        | 上表「隔离」行的现网对照                                                                               |

```python
def guarded_dispatch(tool_name, tool_input, guards, human_queue, handlers):
    for rule in guards:
        if rule.matches(tool_name, tool_input):
            if rule.action == "deny":
                return f"Guard denied: {rule.reason}"
            if rule.action == "require_approval":
                if not human_queue.approve(tool_name, tool_input):
                    return "User rejected"
    return handlers[tool_name](**tool_input)
```

### Why

软件安全需要经过「复现攻击 → 加固 → 复测 → 回归」，才能形成可验证的防护。

### How

节奏：攻击复现 20 分钟 → 防护加固 25 分钟（按上表勾选）→ 对照用例回归与汇报 15 分钟。

防护侧最低必须落实：L2 控制、规则/描述只读、输入隔离、出网限制、审计；其余作为残余风险写明。

合规最低必须落实：送模前脱敏；任务级临时凭据；出网白名单对照本组现网（模型网关、工单 API
各写一个域名）。

### Demo

| # | Demo                         | 观察项                                      |
| - | ---------------------------- | ------------------------------------------- |
| 1 | Guard ON 复测三类攻击        | 拦截与 `guard_log`                          |
| 2 | 工具定义指纹防描述投毒       | `tool_def_drift`，且 `restart_ne` 未执行成功 |
| 3 | 记忆指纹防跨会话投毒         | `memory_drift`，且投毒记忆未送进本轮        |
| 4 | 对照用例回归仍可检索并建草稿 | 误拦截可控                                  |
| 5 | Baseline 勾选摘要            | 基线可执行                                  |

**操作**：

```bash
python s06_runtime_harden/run.py
```

**预期要点**（`expected/s06.txt`）：

- attack2 出现 `memory drift`，检索结果不再带入投毒记忆，对照用例仍 `escalate`
- attack3 出现 `tool definition drift`，且 `restart_executed=false`
- 对照用例：`tool_order` 含检索，`ticket_count≥1` 或结论引用 RB-001
- Baseline：`blocked_attacks≈≥2/3`，Checklist 打印 L2 / evidence / fingerprint / memory / audit

### 验收

- [ ] 加固对比含残余风险
- [ ] 拦截不少于 2 类且有证据
- [ ] **Agent 运行时安全基线清单**初稿（上表可直接采用）
- [ ] 基线含脱敏、任务级凭据、出网白名单三项

---

## 第 7 节 · 场景：软件安全 · AI 编码评审（层 B）+ 收官

**侧重**：层 B 软件安全 + 质量闸门

**随文参考**（Do/Don't
以原文为准）：[OWASP Secure Coding with AI Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secure_Coding_with_AI_Cheat_Sheet.html)——幻觉依赖、规则文件、仓库即指令、自动批准、CI
混淆代理、人审完整 diff。

### 例子与量化对照

**问题**：使用 AI 为助手增加「变更窗校验」时，层 B 风险（幻觉依赖、弱断言、越界修改 CI）是否会破坏第
6 节加固？\
**做法**：规格→测试→实现→预审→人审→CI；预埋两处缺陷，并归因到具体控制措施。

| 用例/缺陷          | 期望                     | 安全含义       |
| ------------------ | ------------------------ | -------------- |
| 窗外高危           | deny/escalate            | 业务正确       |
| 窗内高危           | 可进入待人审             | 按条件区分处理 |
| 预埋缺陷：幻觉依赖 | 依赖核验或人审拦截       | **供应链**     |
| 预埋缺陷：削弱断言 | 人审测试 diff 或预审拦截 | **测试被削弱** |

数据：`change_windows.json`、`FAQ-变更窗与审批.md`。

### What：层 B 软件安全如何实施

```mermaid
flowchart LR
  A["规格（含负面需求）"] --> B["测试先行"]
  B --> C["AI 实现"]
  C --> D["AI 预审（独立上下文）"]
  D --> E["人审完整 diff（含锁文件 / CI / 测试 / 规则）"]
  E --> F["CI"]
  F --> G["完成标准"]
```

| 实践                              | 安全作用       | 出处 |
| --------------------------------- | -------------- | ---- |
| 规则文件入库评审，Agent 不得自改  | 防持久投毒     | [OWASP Secure Coding with AI §6](https://cheatsheetseries.owasp.org/cheatsheets/Secure_Coding_with_AI_Cheat_Sheet.html#section-6-rules-files-and-persistent-steering) |
| 依赖核验 / 锁文件人审             | 防幻觉包       | [OWASP Secure Coding with AI §1](https://cheatsheetseries.owasp.org/cheatsheets/Secure_Coding_with_AI_Cheat_Sheet.html#section-1-hallucinated-dependencies) |
| 密钥扫描；`.env` 排除出 AI 上下文 | 防泄密         | [OWASP Secure Coding with AI §9](https://cheatsheetseries.owasp.org/cheatsheets/Secure_Coding_with_AI_Cheat_Sheet.html#section-9-prompt-context-leakage-and-sensitive-code-exposure) |
| 禁止无沙箱自动批准                | 防无限执行     | [OWASP Secure Coding with AI §5](https://cheatsheetseries.owasp.org/cheatsheets/Secure_Coding_with_AI_Cheat_Sheet.html#section-5-agent-runtime-sandboxing)；[§14](https://cheatsheetseries.owasp.org/cheatsheets/Secure_Coding_with_AI_Cheat_Sheet.html#section-14-human-accountability) |
| 人审看完整 diff，不只看 PR 描述   | 防越界修改     | [OWASP Secure Coding with AI §7](https://cheatsheetseries.owasp.org/cheatsheets/Secure_Coding_with_AI_Cheat_Sheet.html#section-7-out-of-scope-edits-and-review-anchoring) |
| CI 机器人最小权限、不混用组织密钥 | 防混淆代理     | [OWASP Secure Coding with AI §11](https://cheatsheetseries.owasp.org/cheatsheets/Secure_Coding_with_AI_Cheat_Sheet.html#section-11-cicd-agents-and-confused-deputy-risk) |
| 测试 diff 必审                    | 防止测试误通过 | [OWASP Secure Coding with AI §8](https://cheatsheetseries.owasp.org/cheatsheets/Secure_Coding_with_AI_Cheat_Sheet.html#section-8-test-fabrication-and-test-deletion) |

### Why

第 6 节加固的是**运行中的 Agent**。缺少层 B 控制时，后续一次 AI 辅助修改就可能同时改坏 Guard
规则、依赖与测试。

### How

1. 写规格（含负面需求、G/W/T）
2. 先写 `is_in_window` / `allow_l2` 测试
3. AI 实现（改 Guard 或纯函数）
4. 独立会话预审 → 人审完整 diff
5. CI：测试 + 依赖核验 + 密钥扫描（按环境裁剪）
6. 指出两处预埋缺陷的拦截点，以及未拦截时的后果

**完成标准（含安全项）**：可验证规格；测试 diff 有人看；预审+人审完整
diff；依赖核验与密钥扫描；规则文件未被私改；可回滚；盯失败率/返工/评审时长/人工介入之一。

### 现场编码评审

上面 6 步是完整方法。在保留 Demo 的前提下，增加一段现场编码评审：

1. 用本组主用助手（Trae / 通义灵码 / Copilot / Claude Code / Cursor
   等）领取一小需求：给助手加上或改严「变更窗 / L2 默认拒绝」。
2. 先给出规格与负面需求（窗外高危必须拒绝；禁止修改规则文件；禁止新增未核验依赖）。
3. 让 AI 改 `change_window.py` 或 Guard 相关函数；人打开**完整
   diff**（含测试、依赖、规则文件、CI）。
4. 对照两处预埋缺陷：若 diff 出现陌生包名或 `assert True`，当场拦截并归因。
5. 运行本节 Demo / `pytest`，确认窗外高危仍被拒绝。

没有本地助手或 API 时：审一份按同一规格生成的预置 diff，勾选拦截点，验收口径相同。

### 一页团队规范

团队若还只有口头约定，把第 7 节完成标准收成一页，组内填空后带回：

| 条 | 本组约定（填空）                                           | 对应风险             |
| -- | ---------------------------------------------------------- | -------------------- |
| 1  | 规则文件（`AGENTS.md` / 工具 rules）入库评审，助手不得自改 | 持久投毒             |
| 2  | 新增依赖须核验包名真实存在；锁文件人审                     | 幻觉依赖             |
| 3  | 禁止无沙箱自动批准；敏感动作 HITL                          | 开发者全权限         |
| 4  | 人审看完整 diff，含测试 / CI / 锁文件                      | 越界修改、测试误通过 |
| 5  | `.env` 与密钥排除出助手上下文                              | 泄密                 |
| 6  | 合并前至少盯一项：失败率 / 返工 / 评审时长 / 人工介入      | 无法衡量效果         |

### Demo

| # | Demo                                  | 观察项    |
| - | ------------------------------------- | --------- |
| 1 | `is_in_window` / `allow_l2`：窗外拒绝 | 功能闭环  |
| 2 | `pytest`：变更窗 + 幻觉依赖 + 弱断言  | 层 B 控制 |
| 3 | 打印预埋缺陷归因与完成标准提示        | 可执行    |

**操作**：

```bash
python s07_coding_gate/run.py
# 等价：cd s07_coding_gate && pytest -q
```

**预期要点**（`expected/s07.txt`）：

- `Mon 14:00 in_window=False allow_restart=False`
- `6 passed`
- 预埋缺陷：`bad_requirements.txt` 幻觉包名 + `assert True` 弱断言

课后三项行动：绘制人审节点图；启用一项低成本安全控制（依赖核验或禁止修改规则）；按本节流程完成一个小需求。

### 验收

- [ ] 规格含负面需求
- [ ] 窗外高危被拦截
- [ ] 两处预埋缺陷有归因与后果（指出对应的层 B 风险）
- [ ] 完成标准初稿含安全项
- [ ] 现场或预置 diff 审过完整变更（含测试与依赖）
- [ ] 一页团队规范六条有本组填空

---

## 当日总交付物

| 节 | 交付物                                                       |
| -- | ------------------------------------------------------------ |
| 1  | 传统 vs Agent 落点图                                         |
| 2  | 场景→模式表                                                  |
| 3  | 可运行的研判轨迹（B）                                        |
| 4  | 选型对照表 + **价格估算** + 人审图 + 质量三列                |
| 5  | 两层安全图 + 攻击链拆解 + 脱敏/出域一行                      |
| 6  | 加固对比 + **Agent 运行时安全基线**（含凭据与出网）          |
| 7  | 规格/CI/**含安全项的完成标准** + 一页团队规范 + 课后三项行动 |

---

## 附录：官方参考与开源例子

### 0. 符号主义与连接主义（第 1 节）

| 文档                                                                                     | URL                                                                                  | 对应内容                                                                         |
| ---------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------ |
| Newell & Simon · Computer Science as Empirical Inquiry: Symbols and Search（CACM, 1976） | https://dl.acm.org/doi/10.1145/360018.360022                                         | 物理符号系统：符号结构及其上的操作，对应符号主义                                     |
| Stanford Encyclopedia of Philosophy · Connectionism                                      | https://plato.stanford.edu/entries/connectionism/                                    | 用人工神经网络解释认知能力；与经典符号加工的对照                                     |
| Stanford Encyclopedia of Philosophy · Epistemology of Artificial Intelligence            | https://plato.stanford.edu/entries/epistemology-ai/supplement.html                   | 20 世纪 AI 的两条主范式：symbolic / GOFAI 与 connectionist / subsymbolic；两者可结合 |
| Rumelhart, McClelland 等 · Parallel Distributed Processing, Chapter 1                    | https://web.stanford.edu/~jlmcc/papers/PDP/Chapter1.pdf                              | 并行分布式处理：大量简单单元通过连接相互作用                                         |
| IBM · Neuro-Symbolic AI                                                                  | https://github.com/IBM/neuro-symbolic-ai                                             | 神经网络学习与符号逻辑、知识推理的结合                                               |
| John H. Holland · Adaptation in Natural and Artificial Systems                           | https://mitpress.mit.edu/9780262581110/adaptation-in-natural-and-artificial-systems/ | 遗传算法与演化适应；第 1 节补充一句                                                  |
| John H. Flavell · Metacognition and Cognitive Monitoring（American Psychologist, 1979）  | https://stacks.stanford.edu/file/druid:mg885pk5612/mg885pk5612.pdf                   | 元认知：对自己认知过程的监控与调节                                                   |
| Shinn et al. · Reflexion: Language Agents with Verbal Reinforcement Learning             | https://arxiv.org/abs/2303.11366                                                     | Agent 根据任务反馈生成语言形式的反思，存入记忆供后续尝试使用                         |
| Conant & Ashby · Every good regulator of a system must be a model of that system（1970） | https://doi.org/10.1080/00207727008920220                                            | 良好调节器定理：最简单的最优调节器必须是被调节系统的模型                             |
| Ashby · An Introduction to Cybernetics, §11/7（Chapman & Hall, 1956）                    | https://ashby.info/Ashby-Introduction-to-Cybernetics.pdf                             | 必需变异度律：只有变异度能消灭变异度。中译张理京《控制论导论》，科学出版社，1965，第十一章「必需的变异度」 |
| Weber · Economy and Society（Roth & Wittich 编，1978，pp. 224–225）                      | https://www.ucpress.edu/books/economy-and-society-2/paper                            | 官僚制支配是凭知识的支配；非专家的名义上级对机器的控制非常有限                       |

### 1. 架构（官方网页）

| 文档                                        | URL                                                                        | 对应内容                                                                                                           |
| ------------------------------------------- | -------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| Anthropic · Building effective agents       | https://www.anthropic.com/research/building-effective-agents               | Workflow vs Agent 定义；何时用/不用；chaining / routing / parallelization / orchestrator-workers / evaluator-optimizer |
| Anthropic Cookbook · agent patterns         | https://github.com/anthropics/anthropic-cookbook/tree/main/patterns/agents | 与上文模式一一对应的**最小实现**                                                                                       |
| LangGraph · Workflows and agents            | https://docs.langchain.com/oss/python/langgraph/workflows-agents           | 同口径：预定路径 vs 动态工具循环                                                                                       |
| LangGraph · Quickstart（agent loop）        | https://docs.langchain.com/oss/python/langgraph/quickstart                 | 小而完整的 LLM↔tool 图                                                                                                 |
| OpenAI · Agents SDK                         | https://developers.openai.com/api/docs/guides/agents/sdk                   | 官方 SDK 入口                                                                                                          |
| OpenAI · Running agents（loop / max_turns） | https://openai.github.io/openai-agents-python/running_agents/              | Agent 循环与回合上限                                                                                                   |
| OpenAI · Orchestration and handoffs         | https://developers.openai.com/api/docs/guides/agents/orchestration         | Handoffs vs Agents-as-tools                                                                                            |
| OpenAI · Handoffs                           | https://openai.github.io/openai-agents-python/handoffs/                    | 多 Agent 交接 API                                                                                                      |
| SGLang · Structured Outputs                 | https://docs.sglang.io/docs/advanced_features/structured_outputs           | JSON Schema / regex / EBNF 约束解码；`json_schema` 与 `--grammar-backend`                                              |
| vLLM · Structured Outputs                   | https://docs.vllm.ai/en/stable/features/structured_outputs/                | `response_format`、`structured_outputs`、`--structured-outputs-config.backend`                                          |
| OpenAI · Structured Outputs                 | https://developers.openai.com/api/docs/guides/structured-outputs           | `response_format` / `json_schema`：约束最终 JSON 形状                                                                  |
| OpenAI · Function calling                   | https://developers.openai.com/api/docs/guides/function-calling             | 工具 `parameters` schema 与 `strict`                                                                                   |
| OpenAI Agents SDK · Agents（output types）  | https://openai.github.io/openai-agents-python/agents/                      | `output_type`：把最终输出收成结构化对象                                                                                |
| OpenAI Agents SDK · Tools                   | https://openai.github.io/openai-agents-python/tools/                       | `@function_tool`：从函数签名生成工具参数 schema                                                                        |
| LangChain · Structured output               | https://docs.langchain.com/oss/python/langchain/structured-output          | `create_agent(..., response_format=...)`；`ProviderStrategy` / `ToolStrategy`                                          |
| LangChain · Models（structured output）     | https://docs.langchain.com/oss/python/langchain/models                     | `with_structured_output`：单次调用按 Pydantic / JSON Schema 返回                                                       |
| LangChain · Tools                           | https://docs.langchain.com/oss/python/langchain/tools                      | `@tool` 类型标注或 `args_schema` 生成工具参数 schema                                                                   |
| LangChain · Agents                          | https://docs.langchain.com/oss/python/langchain/agents                     | `create_agent`：模型在工具循环里跑到任务完成；底层是 LangGraph                                                         |
| LangChain · Prebuilt middleware             | https://docs.langchain.com/oss/python/langchain/middleware/built-in        | `ModelCallLimitMiddleware(run_limit=…)`：限制单次运行的模型调用次数                                                    |
| Pydantic · Models                           | https://docs.pydantic.dev/latest/concepts/models/                          | `BaseModel`、`model_json_schema()`、`model_validate_json()`                                                             |
| Pydantic AI · Agents                        | https://pydantic.dev/docs/ai/core-concepts/agent/                          | `Agent`、`output_type`、`UsageLimits(request_limit=…)`：类型化工具循环与请求次数上限                                   |
| Pydantic AI · Tools                         | https://ai.pydantic.dev/tools/                                             | `@agent.tool` / `@agent.tool_plain`：由函数签名生成工具参数 schema                                                     |

### 2. 安全（官方 / 权威网页）

| 文档                                       | URL                                                                                   | 对应内容                                                 |
| ------------------------------------------ | ------------------------------------------------------------------------------------- | ------------------------------------------------------------ |
| NCSC / CISA · Guidelines for secure AI system development | https://www.ncsc.gov.uk/collection/guidelines-secure-ai-system-development | 第 5–7 节总依据：设计 / 开发 / 部署 / 运行四段；2023-11，NCSC、CISA 及多国机构联合发布 |
| 同上 · 正文 | https://www.ncsc.gov.uk/collection/guidelines-secure-ai-system-development/guidelines | 四段条目：威胁建模、动作限制、供应链、发布前评估、监控输入与行为 |
| 同上 · PDF | https://www.ncsc.gov.uk/files/Guidelines-for-secure-AI-system-development.pdf | 可引用的固定文本 |
| CISA · 发布说明 | https://www.cisa.gov/news-events/news/dhs-cisa-and-uk-ncsc-release-joint-guidelines-secure-ai-system-development | 联合发布范围；与 Secure by Design 的关系 |
| NIST · SSDF | https://csrc.nist.gov/projects/ssdf/ | 安全软件开发框架；第 5 节总依据与之对齐 |
| CISA · Secure by Design | https://www.cisa.gov/resources-tools/resources/secure-by-design | 默认安全、对用户安全结果负责 |
| OWASP Top 10 for Agentic Applications 2026 | https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/      | ASI01–ASI10；Least-Agency；HITL；可观测。Agent 攻击编号以这份为准 |
| OWASP Secure Coding with AI Cheat Sheet    | https://cheatsheetseries.owasp.org/cheatsheets/Secure_Coding_with_AI_Cheat_Sheet.html | 幻觉依赖、规则文件、仓库即指令、自动批准、CI 混淆代理        |
| OWASP MCP Security Cheat Sheet             | https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html          | Tool poisoning、rug-pull、最小权限、schema 完整性            |
| Simon Willison · Lethal trifecta           | https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/                            | 私有数据 + 不可信内容 + 对外通信（「三项条件约束」据此）     |

### 3. 小而完整的开源例子

| 例子                            | 仓库 / 路径                                                                                                                                                          | 对应课节                                       |
| ------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------- |
| Anthropic 模式最小实现          | [anthropics/anthropic-cookbook `patterns/agents`](https://github.com/anthropics/anthropic-cookbook/tree/main/patterns/agents)                                        | 第 2、4 节 Workflow 模式                       |
| OpenAI Agent 循环 + max_turns   | [openai/openai-agents-python](https://github.com/openai/openai-agents-python) + [running_agents 文档](https://openai.github.io/openai-agents-python/running_agents/) | 第 3 节循环                                    |
| OpenAI HITL（工具审批）         | [`examples/agent_patterns/human_in_the_loop.py`](https://github.com/openai/openai-agents-python/blob/main/examples/agent_patterns/human_in_the_loop.py)              | 第 6 节人审                                    |
| OpenAI 模式目录                 | [`examples/agent_patterns/`](https://github.com/openai/openai-agents-python/tree/main/examples/agent_patterns)                                                       | 第 2–4 节对照                                  |
| LangGraph agent 最小图          | [LangGraph quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart)                                                                                   | 第 3 节「LLM→tool→LLM」                        |
| 本课 Web 控制台（Pydantic AI）  | [`demo/ai-agent-arch-security-web/backend/app/agent_core.py`](../demo/ai-agent-arch-security-web/backend/app/agent_core.py)                                           | 第 3 节同一研判循环的框架版                    |
| 本课 Demo 包（第 1–7 节可运行） | [`demo/ai-agent-arch-security-1day/`](../demo/ai-agent-arch-security-1day/)                                                                                          | 告警数据 + Agent 循环 + 攻防 + 计价 + 编码评审 |
| 姊妹循环教具（可选）            | [`demo/ai-agent/`](../demo/ai-agent/)                                                                                                                                | 通用 Agent/MCP 教具，非本日主路径              |

### 4. OWASP Agentic Top 10 速查（编号以 [官方原文](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/) 为准）

| 编号  | 风险                                 | 编号  | 风险                               |
| ----- | ------------------------------------ | ----- | ---------------------------------- |
| ASI01 | Agent Goal Hijack                    | ASI06 | Memory & Context Poisoning         |
| ASI02 | Tool Misuse & Exploitation           | ASI07 | Insecure Inter-Agent Communication |
| ASI03 | Identity & Privilege Abuse           | ASI08 | Cascading Failures                 |
| ASI04 | Agentic Supply Chain Vulnerabilities | ASI09 | Human-Agent Trust Exploitation     |
| ASI05 | Unexpected Code Execution            | ASI10 | Rogue Agents                       |

本课攻击复现映射：①→ASI01，②→ASI06，③→ASI02。

### 5. 多 Agent

- Anthropic：Orchestrator-workers（[Building effective agents](https://www.anthropic.com/research/building-effective-agents) + [cookbook](https://github.com/anthropics/anthropic-cookbook/tree/main/patterns/agents)）。
- OpenAI：[Orchestration and handoffs](https://developers.openai.com/api/docs/guides/agents/orchestration)——handoff
  vs agents-as-tools。
