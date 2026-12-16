"""Explainable job-matching engine.

Design principle: every point in the final score can be traced back to a
named signal, so the user (and an interviewer) can always ask "why this
score?" and get a concrete answer. An optional LLM layer (see llm.py) can
polish the wording, but the decision itself stays rule-based and testable.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

from .taxonomy import CONFIRM_QUESTIONS, POSITIVE_SIGNALS, RISK_SIGNALS, SKILL_GROUPS


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").lower()).strip()


def find_terms(text: str, terms: list[str]) -> list[str]:
    normalized = normalize(text)
    return [t for t in terms if t.lower() in normalized]


# ---------------------------------------------------------------- parsing

@dataclass
class JobProfile:
    remote_type: str            # 真远程 / 混合 / 现场 / 表述含糊 / 未说明
    salary: str | None
    experience: str | None
    education: str | None
    accepts_intern: bool

    def to_dict(self) -> dict:
        return asdict(self)


def parse_job(job_text: str) -> JobProfile:
    text = normalize(job_text)
    if any(t in text for t in ("远程居家", "居家办公", "全职远程", "远程办公", "线上办公")):
        remote = "真远程"
    elif any(t in text for t in ("混合办公", "混合", "每周到岗", "部分远程")):
        remote = "混合"
    elif any(t in text for t in ("远程面试", "线上面试", "远程沟通")):
        remote = "表述含糊"
    elif any(t in text for t in ("驻场", "客户现场", "到岗", "坐班", "现场办公")):
        remote = "现场"
    else:
        remote = "未说明"

    salary = None
    m = re.search(r"(\d+(?:\.\d+)?)\s*[-~至]\s*(\d+(?:\.\d+)?)\s*(k|千|元/天|元/月|万)", text)
    if m:
        salary = m.group(0).replace(" ", "")

    experience = None
    m = re.search(r"(\d+)\s*[-~至]\s*(\d+)\s*年|(\d+)\s*年以上|经验不限|应届|实习", text)
    if m:
        experience = m.group(0)

    education = None
    for level in ("博士", "硕士", "本科", "大专", "学历不限"):
        if level in text:
            education = level
            break

    accepts_intern = any(t in text for t in ("实习", "应届", "在校", "校招", "2028届", "28届"))
    return JobProfile(remote, salary, experience, education, accepts_intern)


# ---------------------------------------------------------------- analysis

@dataclass
class MatchResult:
    score: int
    level: str
    score_breakdown: dict[str, int]
    matched_skills: dict[str, list[str]]
    missing_skills: dict[str, list[str]]
    positive_signals: list[str]
    risk_signals: list[dict]
    job_profile: dict
    questions: list[str]
    greeting: str
    resume_suggestions: list[str]
    summary: str

    def to_dict(self) -> dict:
        return asdict(self)


def _level(score: int) -> str:
    if score >= 80:
        return "优先投递"
    if score >= 65:
        return "可以投递，先确认风险"
    if score >= 50:
        return "谨慎投递"
    return "不建议投递"


def build_greeting(company: str, role: str, matched: dict, remote_type: str) -> str:
    skills = [s for group in matched.values() for s in group][:4]
    skill_text = "、".join(skills) if skills else "AI应用开发"
    target = f"{company}的{role}" if company and role else (role or company or "贵公司岗位")
    remote_line = "岗位标注可远程办公，与我的求职意向很匹配。" if remote_type == "真远程" else ""
    return (
        f"您好，我是2028届计算机科学与技术本科在读，看到{target}很感兴趣。"
        f"我熟悉{skill_text}，做过AI岗位匹配助手等个人项目，能用AI编程工具独立完成需求拆解、开发和测试。"
        f"{remote_line}我可以长期实习、每周出勤5天，附件是我的简历，期待进一步沟通，谢谢！"
    )


def analyze(resume_text: str, job_text: str, company: str = "", role: str = "") -> MatchResult:
    matched: dict[str, list[str]] = {}
    missing: dict[str, list[str]] = {}
    for group, terms in SKILL_GROUPS.items():
        job_terms = find_terms(job_text, terms)
        resume_terms = set(find_terms(resume_text, terms))
        hit = [t for t in job_terms if t in resume_terms]
        miss = [t for t in job_terms if t not in resume_terms]
        if hit:
            matched[group] = hit
        if miss:
            missing[group] = miss

    positives = [name for name, terms in POSITIVE_SIGNALS.items() if find_terms(job_text, terms)]
    risks = [
        {"name": name, "penalty": cfg["penalty"], "advice": cfg["advice"],
         "evidence": find_terms(job_text, cfg["terms"])}
        for name, cfg in RISK_SIGNALS.items() if find_terms(job_text, cfg["terms"])
    ]
    profile = parse_job(job_text)

    total = sum(len(v) for v in matched.values()) + sum(len(v) for v in missing.values())
    hit_count = sum(len(v) for v in matched.values())
    skill_score = 25 if total == 0 else round(50 * hit_count / total)
    positive_score = min(25, len(positives) * 7)
    risk_penalty = min(45, sum(r["penalty"] for r in risks))
    base = 15
    score = max(0, min(100, base + skill_score + positive_score - risk_penalty))

    suggestions = []
    for group, terms in missing.items():
        suggestions.append(f"补强{group}：岗位要求{'、'.join(terms[:3])}，可在简历项目或技能栏中如实补充相关实践。")
    if profile.remote_type in ("表述含糊", "未说明"):
        suggestions.append("岗位未明确远程方式，沟通时先确认是真远程、混合还是驻场，再决定是否投入面试时间。")
    if not suggestions:
        suggestions.append("技能覆盖较完整，可针对岗位关键词微调简历项目描述的顺序与措辞。")

    summary = (
        f"匹配分{score}（{_level(score)}）：命中技能{hit_count}项"
        f"，正向信号{len(positives)}个（{'、'.join(positives) or '无'}）"
        f"，风险信号{len(risks)}个（{'、'.join(r['name'] for r in risks) or '无'}）"
        f"，远程类型判断为“{profile.remote_type}”。"
    )

    return MatchResult(
        score=score,
        level=_level(score),
        score_breakdown={"基础分": base, "技能匹配": skill_score,
                         "正向信号": positive_score, "风险惩罚": -risk_penalty},
        matched_skills=matched,
        missing_skills=missing,
        positive_signals=positives,
        risk_signals=risks,
        job_profile=profile.to_dict(),
        questions=list(CONFIRM_QUESTIONS),
        greeting=build_greeting(company, role, matched, profile.remote_type),
        resume_suggestions=suggestions,
        summary=summary,
    )


def rank_jobs(resume_text: str, jobs: list[dict]) -> list[dict]:
    """Rank many JDs at once. Each job: {company, role, text}."""
    ranked = []
    for job in jobs:
        result = analyze(resume_text, job.get("text", ""),
                         job.get("company", ""), job.get("role", ""))
        ranked.append({
            "company": job.get("company", ""), "role": job.get("role", ""),
            "score": result.score, "level": result.level,
            "remote_type": result.job_profile["remote_type"],
            "risks": [r["name"] for r in result.risk_signals],
            "summary": result.summary,
        })
    return sorted(ranked, key=lambda x: x["score"], reverse=True)


def interview_prep(resume_text: str, job_text: str, role: str = "") -> dict:
    result = analyze(resume_text, job_text, role=role)
    questions = [
        "请做一个1分钟自我介绍，重点讲与岗位最相关的项目。",
        "你用AI编程工具开发时，如何保证代码质量、如何做测试验证？",
    ]
    for group, terms in result.matched_skills.items():
        questions.append(f"岗位涉及{group}（{'、'.join(terms[:3])}），讲讲你在项目中是怎么用的，遇到过什么问题？")
    for group, terms in result.missing_skills.items():
        questions.append(f"你对{'、'.join(terms[:2])}了解多少？如果入职后需要用到，你打算怎么快速上手？")
    questions += [
        "如果让你独立负责一个AI应用功能，你会如何拆解需求、设计提示词与工具调用、做效果评测？",
        "远程协作时你如何同步进度、处理阻塞？",
    ]
    return {
        "role": role, "match_score": result.score,
        "likely_questions": questions,
        "prepare_topics": [f"{g}：{'、'.join(t[:3])}" for g, t in
                           {**result.matched_skills, **result.missing_skills}.items()],
        "confirm_with_hr": result.questions,
    }
