# evaluation/evaluator.py — 评测引擎

import time
import json
from datetime import datetime
from typing import Optional

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from graph import run_analysis


class EvalResult:
    """单个用例的评测结果"""

    def __init__(self, case_id: str, question: str):
        self.case_id = case_id
        self.question = question
        self.success = False
        self.code_success = False
        self.keyword_pass = False
        self.chart_pass = False
        self.latency = 0.0
        self.output = ""
        self.error = ""
        self.matched_keywords = []
        self.missed_keywords = []

    def to_dict(self) -> dict:
        return {
            "case_id": self.case_id,
            "question": self.question,
            "success": self.success,
            "code_success": self.code_success,
            "keyword_pass": self.keyword_pass,
            "chart_pass": self.chart_pass,
            "latency": round(self.latency, 2),
            "output_preview": self.output[:200],
            "error": self.error,
            "matched_keywords": self.matched_keywords,
            "missed_keywords": self.missed_keywords,
        }


class Evaluator:
    """评测引擎：自动运行用例、判断结果、统计指标"""

    def __init__(self, use_rag: bool = False):
        self.use_rag = use_rag
        self.results: list[EvalResult] = []
        self._cases_cache: list[dict] = []

    def _judge(self, result: EvalResult, case: dict, output: dict):
        """判断单个用例是否通过"""
        result.code_success = output.get("analysis_success", False)

        all_text = " ".join([
            output.get("analysis_output", ""),
            output.get("report", ""),
            str(output.get("chart_files", [])),
        ])
        result.output = all_text

        expected = case.get("expected_keywords", [])
        expected_all = case.get("expected_all_keywords", [])

        matched = [kw for kw in expected if kw in all_text]
        result.matched_keywords = matched

        if expected_all:
            missed = [kw for kw in expected_all if kw not in all_text]
            result.missed_keywords = missed
            result.keyword_pass = len(missed) == 0
        else:
            result.keyword_pass = len(matched) > 0

        chart_files = output.get("chart_files", [])
        if case.get("expect_chart"):
            result.chart_pass = len(chart_files) > 0
        else:
            result.chart_pass = True

        result.success = (
            result.code_success and result.keyword_pass and result.chart_pass
        )

    def run_single(self, case: dict) -> EvalResult:
        """运行单个评测用例"""
        result = EvalResult(case["id"], case["question"])
        start = time.time()

        try:
            output = run_analysis(
                case["question"],
                case["filename"],
                thread_id=f"eval_{case['id']}_{int(time.time())}",
            )
            result.latency = time.time() - start

            if "error" in output:
                result.error = output["error"]
            else:
                self._judge(result, case, output)

        except Exception as e:
            result.latency = time.time() - start
            result.error = f"{type(e).__name__}: {str(e)}"

        return result

    def run_all(self, cases: list[dict], verbose: bool = True):
        """运行所有评测用例"""
        self.results = []
        self._cases_cache = cases
        total = len(cases)

        for i, case in enumerate(cases, 1):
            if verbose:
                print(f"\n[{i}/{total}] {case['id']}: "
                      f"{case['question'][:40]}...")

            result = self.run_single(case)
            self.results.append(result)

            if verbose:
                status = "PASS" if result.success else "FAIL"
                kw_total = len(case.get("expected_keywords", []))
                print(f"  [{status}] {result.latency:.1f}s | "
                      f"code={'OK' if result.code_success else 'FAIL'} | "
                      f"keywords={len(result.matched_keywords)}/{kw_total} | "
                      f"chart={'OK' if result.chart_pass else 'MISS'}")
                if result.error:
                    print(f"  Error: {result.error[:100]}")

        return self.results

    def get_summary(self) -> dict:
        """生成评测摘要统计"""
        if not self.results:
            return {}

        total = len(self.results)
        passed = sum(1 for r in self.results if r.success)
        code_ok = sum(1 for r in self.results if r.code_success)
        keyword_ok = sum(1 for r in self.results if r.keyword_pass)
        chart_ok = sum(1 for r in self.results if r.chart_pass)
        latencies = [r.latency for r in self.results if r.latency > 0]

        by_category = {}
        by_difficulty = {}
        for r in self.results:
            case = next((c for c in self._cases_cache if c["id"] == r.case_id), {})
            cat = case.get("category", "unknown")
            diff = case.get("difficulty", "unknown")

            by_category.setdefault(cat, {"total": 0, "passed": 0})
            by_category[cat]["total"] += 1
            if r.success:
                by_category[cat]["passed"] += 1

            by_difficulty.setdefault(diff, {"total": 0, "passed": 0})
            by_difficulty[diff]["total"] += 1
            if r.success:
                by_difficulty[diff]["passed"] += 1

        return {
            "timestamp": datetime.now().isoformat(),
            "use_rag": self.use_rag,
            "total_cases": total,
            "passed": passed,
            "failed": total - passed,
            "pass_rate": round(passed / total * 100, 1),
            "code_success_rate": round(code_ok / total * 100, 1),
            "keyword_accuracy": round(keyword_ok / total * 100, 1),
            "chart_success_rate": round(chart_ok / total * 100, 1),
            "avg_latency": round(sum(latencies) / len(latencies), 2) if latencies else 0,
            "max_latency": round(max(latencies), 2) if latencies else 0,
            "min_latency": round(min(latencies), 2) if latencies else 0,
            "by_category": by_category,
            "by_difficulty": by_difficulty,
        }

    def run_and_report(self, cases: list[dict], verbose: bool = True) -> dict:
        """运行评测并返回完整报告"""
        self.run_all(cases, verbose=verbose)
        summary = self.get_summary()
        details = [r.to_dict() for r in self.results]
        return {"summary": summary, "details": details}
