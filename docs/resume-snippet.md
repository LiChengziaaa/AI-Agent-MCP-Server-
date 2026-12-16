# 简历项目写法（可直接粘贴）

**JobAgent · AI求职Agent（MCP Server）｜Python 个人项目**
GitHub：https://github.com/LiChengziaaa/AI-Agent-MCP-Server-

- 针对应届生寻找远程 AI 实习时岗位信息混杂的问题，开发 AI 求职 Agent：将简历×JD 匹配、远程类型判断、培训费/外包驻场等风险筛查、投递台账与面试准备封装为 6 个 MCP 工具，可被 Claude Code、Cursor 等 AI 工具直接调用。
- 设计可解释规则引擎：技能图谱分组匹配 + 带权重的风险信号惩罚，匹配分每一分可追溯；区分真远程/混合/驻场与「远程面试」含糊表述；可选接入 DeepSeek/通义等 OpenAI 兼容大模型润色文案，核心流程零第三方依赖、完全离线可用。
- 实现零依赖 MCP Server（stdio JSON-RPC 协议握手）、SQLite 投递台账（自动去重、跟进提醒、回复率统计）、Web 界面与 CLI 三种入口；编写 11 个单元测试覆盖匹配、风险拦截、台账与 MCP 协议，配置 GitHub Actions CI 与 Docker 部署。

注意：写「个人项目」即可，不编造用户量。面试被问开发方式时坦然说用 AI 编程工具辅助，需求拆解、规则设计、测试验证与功能取舍由自己完成。
