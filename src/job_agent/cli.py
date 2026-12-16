"""Command-line interface: analyze / rank / track / serve / mcp."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .engine import analyze, interview_prep
from .tracker import Tracker


def _read(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="job-agent", description="AI求职Agent：岗位匹配、风险筛查与投递台账")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("analyze", help="分析单个岗位")
    p.add_argument("--resume", required=True)
    p.add_argument("--job", required=True)
    p.add_argument("--company", default="")
    p.add_argument("--role", default="")
    p.add_argument("--json", action="store_true", help="输出JSON")

    p = sub.add_parser("prep", help="生成面试准备清单")
    p.add_argument("--resume", required=True)
    p.add_argument("--job", required=True)
    p.add_argument("--role", default="")

    p = sub.add_parser("track", help="记录一次投递")
    p.add_argument("--company", required=True)
    p.add_argument("--role", required=True)
    p.add_argument("--platform", default="")
    p.add_argument("--score", type=int)
    p.add_argument("--db", default="applications.db")

    p = sub.add_parser("stats", help="投递统计与待跟进")
    p.add_argument("--db", default="applications.db")

    p = sub.add_parser("serve", help="启动Web界面")
    p.add_argument("--port", type=int, default=8765)

    sub.add_parser("mcp", help="以MCP Server模式运行（stdio）")

    args = parser.parse_args(argv)

    if args.cmd == "analyze":
        result = analyze(_read(args.resume), _read(args.job), args.company, args.role)
        if args.json:
            print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
        else:
            print(result.summary)
            print("分数构成：", result.score_breakdown)
            print("命中技能：", result.matched_skills)
            print("技能缺口：", result.missing_skills)
            for risk in result.risk_signals:
                print(f"风险：{risk['name']}（{risk['advice']}）")
            print("\n打招呼文案：\n" + result.greeting)
            print("\n建议向HR确认：")
            for q in result.questions:
                print("-", q)
    elif args.cmd == "prep":
        print(json.dumps(interview_prep(_read(args.resume), _read(args.job), args.role),
                         ensure_ascii=False, indent=2))
    elif args.cmd == "track":
        print(Tracker(args.db).add(args.company, args.role, args.platform, args.score))
    elif args.cmd == "stats":
        tracker = Tracker(args.db)
        print(json.dumps({"stats": tracker.stats(), "due_followups": tracker.due_followups()},
                         ensure_ascii=False, indent=2))
    elif args.cmd == "serve":
        from .web import serve
        serve(args.port)
    elif args.cmd == "mcp":
        from .mcp_server import main as mcp_main
        mcp_main()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
