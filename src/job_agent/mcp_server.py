"""MCP (Model Context Protocol) server over stdio, zero dependencies.

Implements the MCP JSON-RPC 2.0 handshake (initialize / tools/list /
tools/call / ping) directly, so any MCP host — Claude Code, Cursor,
WorkBuddy, Qoder, etc. — can call these job-hunting tools without extra
packages. Run it with:

    python -m job_agent.mcp_server

Then register it in your MCP host, e.g.:

    {
      "mcpServers": {
        "job-agent": {
          "command": "python",
          "args": ["-m", "job_agent.mcp_server"],
          "env": {"PYTHONPATH": "/path/to/job-agent-mcp/src"}
        }
      }
    }
"""

from __future__ import annotations

import json
import os
import sys

from .engine import analyze, interview_prep, rank_jobs
from .llm import polish_greeting
from .tracker import Tracker

PROTOCOL_VERSION = "2024-11-05"
SERVER_INFO = {"name": "job-agent-mcp", "version": "1.0.0"}


def _tracker() -> Tracker:
    return Tracker(os.environ.get("JOB_AGENT_DB", "applications.db"))


TOOLS = [
    {
        "name": "analyze_job",
        "description": "分析一份岗位描述与简历的匹配度：返回可解释匹配分、技能命中/缺口、"
                       "远程类型判断、风险信号（培训费/外包驻场等）、HR确认问题和打招呼文案。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "resume_text": {"type": "string", "description": "简历文本"},
                "job_text": {"type": "string", "description": "岗位描述文本"},
                "company": {"type": "string", "default": ""},
                "role": {"type": "string", "default": ""},
            },
            "required": ["resume_text", "job_text"],
        },
    },
    {
        "name": "rank_jobs",
        "description": "批量给多个岗位打分排序，帮用户决定先投哪几家。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "resume_text": {"type": "string"},
                "jobs": {"type": "array", "items": {
                    "type": "object",
                    "properties": {"company": {"type": "string"},
                                   "role": {"type": "string"},
                                   "text": {"type": "string"}},
                    "required": ["text"]}},
            },
            "required": ["resume_text", "jobs"],
        },
    },
    {
        "name": "interview_prep",
        "description": "根据简历与岗位生成面试准备清单：高频问题、要复习的主题、要向HR确认的问题。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "resume_text": {"type": "string"},
                "job_text": {"type": "string"},
                "role": {"type": "string", "default": ""},
            },
            "required": ["resume_text", "job_text"],
        },
    },
    {
        "name": "add_application",
        "description": "把一次投递记入台账（自动去重），并给出3天后的跟进日期。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "company": {"type": "string"}, "role": {"type": "string"},
                "platform": {"type": "string", "default": ""},
                "score": {"type": "integer"},
                "note": {"type": "string", "default": ""},
            },
            "required": ["company", "role"],
        },
    },
    {
        "name": "list_applications",
        "description": "列出投递台账，可按状态筛选；或只看今天到期该跟进的投递。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "status": {"type": "string"},
                "due_only": {"type": "boolean", "default": False},
            },
        },
    },
    {
        "name": "application_stats",
        "description": "投递统计：总数、各状态数量与回复率。",
        "inputSchema": {"type": "object", "properties": {}},
    },
]


def call_tool(name: str, args: dict) -> dict:
    if name == "analyze_job":
        result = analyze(args["resume_text"], args["job_text"],
                         args.get("company", ""), args.get("role", ""))
        data = result.to_dict()
        data["greeting"] = polish_greeting(data["greeting"], args["job_text"])
        return data
    if name == "rank_jobs":
        return {"ranked": rank_jobs(args["resume_text"], args["jobs"])}
    if name == "interview_prep":
        return interview_prep(args["resume_text"], args["job_text"], args.get("role", ""))
    if name == "add_application":
        return _tracker().add(args["company"], args["role"], args.get("platform", ""),
                              args.get("score"), args.get("note", ""))
    if name == "list_applications":
        tracker = _tracker()
        rows = tracker.due_followups() if args.get("due_only") else tracker.list(args.get("status"))
        return {"applications": rows, "count": len(rows)}
    if name == "application_stats":
        return _tracker().stats()
    raise ValueError(f"unknown tool: {name}")


def handle(request: dict) -> dict | None:
    method = request.get("method", "")
    req_id = request.get("id")
    if method.startswith("notifications/"):
        return None
    try:
        if method == "initialize":
            result = {"protocolVersion": PROTOCOL_VERSION,
                      "capabilities": {"tools": {}},
                      "serverInfo": SERVER_INFO}
        elif method == "ping":
            result = {}
        elif method == "tools/list":
            result = {"tools": TOOLS}
        elif method == "tools/call":
            params = request.get("params", {})
            data = call_tool(params["name"], params.get("arguments", {}))
            result = {"content": [{"type": "text",
                                   "text": json.dumps(data, ensure_ascii=False, indent=2)}],
                      "isError": False}
        else:
            return {"jsonrpc": "2.0", "id": req_id,
                    "error": {"code": -32601, "message": f"method not found: {method}"}}
    except Exception as exc:  # surface as tool error, keep the server alive
        result = {"content": [{"type": "text", "text": f"error: {exc}"}], "isError": True}
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
        except json.JSONDecodeError:
            continue
        response = handle(request)
        if response is not None:
            sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
