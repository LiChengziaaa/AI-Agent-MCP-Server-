"""Skill taxonomy and signal dictionaries.

The taxonomy is intentionally data-driven: adding a skill group or a risk
signal is a one-line change here and automatically flows into scoring,
the MCP tools, the web UI and the tests.
"""

SKILL_GROUPS: dict[str, list[str]] = {
    "AI应用/Agent": [
        "agent", "智能体", "mcp", "rag", "大模型", "llm", "prompt",
        "提示词", "function calling", "工具调用", "langchain", "langgraph",
        "dify", "fastgpt", "coze", "向量数据库", "embedding", "微调",
        "ai coding", "ai编程", "cursor", "claude code", "codex",
    ],
    "Python后端": [
        "python", "fastapi", "flask", "django", "爬虫", "自动化脚本",
        "pandas", "数据分析",
    ],
    "Java后端": [
        "java", "spring boot", "springboot", "spring cloud", "mybatis",
        "jvm", "多线程", "并发",
    ],
    "前端/小程序": [
        "微信小程序", "小程序", "vue", "react", "typescript",
        "javascript", "html", "css", "前端",
    ],
    "数据与中间件": [
        "mysql", "redis", "postgresql", "mongodb", "elasticsearch",
        "kafka", "rabbitmq", "sql",
    ],
    "工程工具": [
        "git", "github", "linux", "docker", "kubernetes", "ci/cd",
        "postman", "restful", "api",
    ],
}

POSITIVE_SIGNALS: dict[str, list[str]] = {
    "明确远程": ["远程居家", "居家办公", "全职远程", "远程办公", "线上办公",
                 "不用坐班", "work from home", "remote"],
    "接受应届/实习": ["实习", "应届", "2028届", "28届", "在校", "校招",
                      "可转正", "转正机会", "提前实习"],
    "AI方向": ["ai应用", "大模型", "agent", "智能体", "rag", "mcp",
               "ai coding", "ai编程"],
    "双休/福利明确": ["双休", "五险一金", "弹性工作", "年终奖"],
}

# Each risk carries a penalty weight: money-related risks hurt most.
RISK_SIGNALS: dict[str, dict] = {
    "可能收费培训": {
        "terms": ["培训费", "先培训", "付费培训", "课程费", "押金",
                  "保证金", "培训后上岗", "贷款培训"],
        "penalty": 25,
        "advice": "凡是入职前收费的岗位直接跳过，不要交任何费用。",
    },
    "可能外包/驻场": {
        "terms": ["外包", "驻场", "派遣", "客户现场", "项目派驻",
                  "人力外包", "od", "劳务派遣"],
        "penalty": 12,
        "advice": "确认签约主体与实际工作地点，驻场与远程是两回事。",
    },
    "远程表述含糊": {
        "terms": ["远程面试", "线上面试", "远程沟通", "线上沟通"],
        "penalty": 8,
        "advice": "“远程面试”只说明面试方式，不代表可以远程办公，务必确认。",
    },
    "经验门槛偏高": {
        "terms": ["3-5年", "3年以上", "5年以上", "资深", "高级工程师",
                  "专家", "架构师"],
        "penalty": 10,
        "advice": "经验要求与实习/应届定位不符，投递前先确认是否接受在校生。",
    },
    "学历门槛偏高": {
        "terms": ["硕士", "博士", "研究生学历", "985", "211"],
        "penalty": 10,
        "advice": "学历门槛可能在简历筛选阶段直接卡掉，先问清是否硬性要求。",
    },
    "疑似销售/客服": {
        "terms": ["销售", "客服", "主播", "派单", "社群运营", "电话邀约",
                  "地推", "刷单"],
        "penalty": 15,
        "advice": "岗位实质可能不是开发岗，确认日常工作内容再投。",
    },
    "薪资表述异常": {
        "terms": ["日结", "周结", "按单结算", "提成上不封顶", "轻松月入"],
        "penalty": 8,
        "advice": "结算方式异常时确认保底、结算周期与签约主体。",
    },
}

CONFIRM_QUESTIONS = [
    "是否接受2028届提前实习，实习周期和每周出勤天数要求是什么？",
    "工作方式是真远程居家、混合办公，还是需要到客户现场驻场？",
    "签约主体全称是什么，社保缴纳地在哪里，是直签还是外包/派遣？",
    "是否有转正HC，转正考核标准是什么？",
    "薪资形式和结算周期是什么，是否存在培训费、押金或课程费用？",
]
