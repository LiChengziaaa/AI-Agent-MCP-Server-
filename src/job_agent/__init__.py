"""job-agent-mcp: AI求职Agent —— 岗位匹配、风险筛查、投递台账，MCP + Web + CLI 三入口。"""

from .engine import analyze, interview_prep, parse_job, rank_jobs

__version__ = "1.0.0"
__all__ = ["analyze", "interview_prep", "parse_job", "rank_jobs", "__version__"]
