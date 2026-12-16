import unittest

from job_agent.engine import analyze, interview_prep, parse_job, rank_jobs

RESUME = ("2028届计算机科学与技术本科在读，熟悉Python、FastAPI、Java、Spring Boot、"
          "MySQL、Git、Docker，做过微信小程序，了解大模型、Agent、MCP、RAG、Prompt。")
GOOD_JOB = ("AI应用开发实习生，远程居家办公，接受2028届提前实习，可转正。"
            "熟悉Python、FastAPI，了解MCP、RAG，薪资200-300元/天，双休。")
RISKY_JOB = "线上面试后到客户现场驻场，需先付费培训缴纳培训费，3年以上经验，硕士学历。"


class TestAnalyze(unittest.TestCase):
    def test_good_remote_ai_job_scores_high(self):
        r = analyze(RESUME, GOOD_JOB, "示例科技", "AI应用开发实习生")
        self.assertGreaterEqual(r.score, 75)
        self.assertEqual(r.job_profile["remote_type"], "真远程")
        self.assertEqual(r.risk_signals, [])
        self.assertIn("示例科技", r.greeting)

    def test_risky_job_is_penalized_and_flagged(self):
        r = analyze(RESUME, RISKY_JOB)
        names = [x["name"] for x in r.risk_signals]
        self.assertIn("可能收费培训", names)
        self.assertIn("可能外包/驻场", names)
        self.assertLess(r.score, 50)
        self.assertEqual(r.level, "不建议投递")

    def test_score_breakdown_sums_to_score(self):
        r = analyze(RESUME, GOOD_JOB)
        self.assertEqual(sum(r.score_breakdown.values()), r.score)

    def test_parse_job_extracts_fields(self):
        p = parse_job(GOOD_JOB)
        self.assertEqual(p.salary, "200-300元/天")
        self.assertTrue(p.accepts_intern)

    def test_rank_jobs_orders_by_score(self):
        ranked = rank_jobs(RESUME, [
            {"company": "风险公司", "role": "助理", "text": RISKY_JOB},
            {"company": "好公司", "role": "AI实习生", "text": GOOD_JOB},
        ])
        self.assertEqual(ranked[0]["company"], "好公司")

    def test_interview_prep_has_questions(self):
        prep = interview_prep(RESUME, GOOD_JOB, "AI应用开发实习生")
        self.assertGreaterEqual(len(prep["likely_questions"]), 4)
        self.assertEqual(len(prep["confirm_with_hr"]), 5)


if __name__ == "__main__":
    unittest.main()
