# JobAgent · AI求职Agent（MCP Server）

> 把「找远程 AI 实习」这件事做成一个能被 AI 直接调用的工具：岗位匹配、远程风险筛查、投递台账、面试准备，一个 MCP Server 全搞定。

[![CI](https://github.com/LiChengziaaa/AI-Agent-MCP-Server-/actions/workflows/ci.yml/badge.svg)](https://github.com/LiChengziaaa/AI-Agent-MCP-Server-/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![MCP](https://img.shields.io/badge/MCP-stdio%20JSON--RPC-purple)
![License](https://img.shields.io/badge/License-MIT-green)

## 为什么做这个项目

在 BOSS直聘、智联等平台找远程 AI / Java / Python 实习时，岗位信息非常混杂：

- 写「远程面试」≠ 可以远程办公，可能入职就要驻场；
- 有些岗位要先交**培训费/押金**，有些是**外包派遣**；
- 有些要求硕士、3–5 年经验，应届生投了也是白投；
- 投了几百家之后，谁回复了、该跟进谁，全靠脑子记。

JobAgent 把判断过程拆成**可解释的规则引擎**，并通过 **MCP（Model Context Protocol）** 暴露给 Claude Code、Cursor、WorkBuddy、Qoder 等 AI 工具直接调用——这正是现在 AI 应用开发岗最看重的能力：**给大模型做工具（Tool / MCP Server），而不是只会调 API 聊天。**

## 功能

| 能力 | 说明 |
|---|---|
| 🎯 岗位匹配评分 | 简历 × JD 技能命中/缺口分组统计，0–100 分且**每一分可解释**（分数构成全公开） |
| 🏠 远程类型判断 | 区分真远程 / 混合 / 现场 / 表述含糊 / 未说明，专治「远程面试」话术 |
| 🚨 风险筛查 | 培训费、外包驻场、经验/学历门槛、销售客服伪装、薪资异常，带权重惩罚与应对建议 |
| ✍️ 打招呼文案 | 按公司、岗位、命中技能生成定制文案，可选 LLM 润色 |
| 📋 投递台账 | SQLite 记录投递、自动去重、3 天跟进提醒、回复率统计 |
| 🎤 面试准备 | 按命中/缺口技能生成高频问题与复习主题 |
| 🔌 MCP Server | 6 个工具，零第三方依赖的 stdio JSON-RPC 实现，任何 MCP 宿主可接入 |
| 🌐 Web 界面 | 零依赖本地 Web UI，粘贴即分析 |
| 🤖 可选 LLM 层 | 兼容 DeepSeek / Qwen / OpenAI 等 OpenAI 兼容接口，没 Key 也能完整离线运行 |

## 架构

```mermaid
flowchart LR
    subgraph Hosts["AI 宿主 / 入口"]
        A["Claude Code / Cursor<br/>WorkBuddy / Qoder"]
        B["Web UI"]
        C["CLI"]
    end
    A -->|"MCP · stdio JSON-RPC"| M["mcp_server.py<br/>6 个工具"]
    B -->|"HTTP JSON API"| W["web.py"]
    C --> E
    M --> E["engine.py<br/>可解释规则引擎"]
    W --> E
    E --> T["taxonomy.py<br/>技能图谱 / 信号词典"]
    M --> DB[("tracker.py<br/>SQLite 台账")]
    E -.->|"可选"| L["llm.py<br/>OpenAI 兼容接口"]
```

设计原则：**决策用规则（可解释、可测试），表达用 LLM（可选）**。评分永远能回答「为什么是这个分」，LLM 只负责把文案说得更自然，挂了也不影响核心流程。

## 快速开始

零第三方依赖，Python 3.10+ 即可：

```bash
git clone https://github.com/LiChengziaaa/AI-Agent-MCP-Server-.git
cd AI-Agent-MCP-Server-

# 1) 命令行分析一个岗位
PYTHONPATH=src python -m job_agent.cli analyze \
  --resume examples/resume.txt --job examples/job.txt \
  --company 示例科技 --role AI应用开发实习生

# 2) 启动 Web 界面
PYTHONPATH=src python -m job_agent.cli serve --port 8765
# 打开 http://127.0.0.1:8765

# 3) 跑测试
PYTHONPATH=src python -m unittest discover -s tests -v
```

也可以用 Docker：`docker compose up`，然后打开 http://127.0.0.1:8765 。

示例输出（节选）：

```text
匹配分90（优先投递）：命中技能8项，正向信号4个（明确远程、接受应届/实习、AI方向、双休/福利明确），风险信号0个，远程类型判断为“真远程”。
分数构成： {'基础分': 15, '技能匹配': 50, '正向信号': 25, '风险惩罚': 0}
```

换成带培训费/驻场的 JD，分数会被风险惩罚直接打到「不建议投递」，并逐条说明原因。

## 接入 MCP 宿主

在 Claude Code / Cursor 等工具的 MCP 配置中加入：

```json
{
  "mcpServers": {
    "job-agent": {
      "command": "python",
      "args": ["-m", "job_agent.mcp_server"],
      "env": { "PYTHONPATH": "/path/to/AI-Agent-MCP-Server-/src" }
    }
  }
}
```

然后就可以直接对 AI 说：

> 「用 job-agent 分析一下这个 JD 和我的简历匹不匹配，顺便帮我记到投递台账里。」

### MCP 工具列表

| 工具 | 作用 |
|---|---|
| `analyze_job` | 单岗位匹配分析（评分/技能/风险/文案/确认问题） |
| `rank_jobs` | 多个岗位批量打分排序，先投哪家一目了然 |
| `interview_prep` | 面试高频问题 + 复习主题 + 向 HR 确认的问题 |
| `add_application` | 记录投递（自动去重，生成跟进日期） |
| `list_applications` | 查台账 / 只看今天到期该跟进的 |
| `application_stats` | 投递总数、各状态数量、回复率 |

仓库里还附带一个 **Agent Skill**（`skills/job-hunting/SKILL.md`），把「先查回复 → 再筛新岗 → 投递后记台账」的求职工作流封装成可复用的技能包。

## 可选：接入大模型润色文案

复制 `.env.example` 并填入任意 OpenAI 兼容接口的 Key（DeepSeek / 通义千问 / OpenAI 均可）：

```bash
export LLM_API_KEY=sk-...
export LLM_BASE_URL=https://api.deepseek.com/v1
export LLM_MODEL=deepseek-chat
```

不填也能用——核心功能完全离线。

## 项目结构

```text
job-agent-mcp/
├── src/job_agent/
│   ├── engine.py       # 可解释匹配引擎（评分/风险/文案/面试准备）
│   ├── taxonomy.py     # 技能图谱与信号词典（数据驱动，易扩展）
│   ├── mcp_server.py   # MCP Server（stdio JSON-RPC，零依赖）
│   ├── tracker.py      # SQLite 投递台账（去重/跟进/统计）
│   ├── llm.py          # 可选 LLM 润色层（OpenAI 兼容，失败自动降级）
│   ├── web.py          # 零依赖 Web UI + JSON API
│   └── cli.py          # 命令行入口
├── web/index.html      # Web 界面
├── skills/job-hunting/ # Agent Skill 技能包
├── examples/           # 示例简历与 JD（含一个高风险 JD）
├── tests/              # 单元测试（引擎/台账/MCP 协议）
├── docs/               # 面试讲解稿
├── Dockerfile / docker-compose.yml
└── .github/workflows/  # CI（Python 3.10–3.12）
```

## 后续规划

- [ ] RAG 简历知识库：把个人项目建成向量库，针对 JD 生成更贴合的自我介绍
- [ ] 公司核查模块：工商状态、参保人数、经营异常、网评摘要
- [ ] 语义匹配：用 embedding 补充关键词匹配，识别同义技能表述
- [ ] 投递数据看板：回复率、岗位类型分布、跟进提醒可视化

## License

MIT
