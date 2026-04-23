from __future__ import annotations

import logging
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from anthropic import Anthropic

from agents import (
    AnalysisAgent,
    ClarifierAgent,
    DeepResearchAgent,
    FactCheckerAgent,
    FormatValidatorAgent,
    ReportOutputAgent,
    ReportWriterAgent,
)
from schemas import PatentReport, ValidationResult

logger = logging.getLogger(__name__)


class PatentReportOrchestrator:
    """전체 파이프라인 제어: Clarify → Research → Analyze → Write → Validate → Output."""

    def __init__(
        self,
        client: Anthropic | None = None,
        review_max_iter: int | None = None,
    ) -> None:
        self.client = client or Anthropic()
        self.review_max_iter = review_max_iter or int(
            os.getenv("PATENT_AGENT_REVIEW_MAX_ITER", "3")
        )
        # 모든 에이전트는 같은 클라이언트를 공유 → 연결 재사용
        self.clarifier = ClarifierAgent(self.client)
        self.researcher = DeepResearchAgent(self.client)
        self.analyzer = AnalysisAgent(self.client)
        self.writer = ReportWriterAgent(self.client)
        self.fact_checker = FactCheckerAgent(self.client)
        self.format_validator = FormatValidatorAgent(self.client)
        self.outputter = ReportOutputAgent(self.client)

    def run(self, raw_description: str, out_dir: str | Path = "output") -> dict:
        logger.info("=" * 60)
        logger.info("[Orchestrator] START")
        logger.info("=" * 60)

        # 1) Clarify
        logger.info("[Step 1/7] ClarifierAgent")
        clarified = self.clarifier.run(raw_description)
        logger.info("  → title=%s | %d keywords | %d open_questions",
                    clarified.title, len(clarified.keywords),
                    len(clarified.open_questions))

        # 2) Deep Research (with internal loop)
        logger.info("[Step 2/7] DeepResearchAgent")
        research = self.researcher.run(clarified)
        logger.info("  → %d findings | coverage=%.2f | iter=%d",
                    len(research.findings), research.coverage_score, research.iterations)

        # 3) Analysis
        logger.info("[Step 3/7] AnalysisAgent")
        analysis = self.analyzer.run(clarified, research)
        logger.info("  → %d novelty points | %d structured_claims",
                    len(analysis.novelty_points), len(analysis.structured_claims))

        # 4~6) Write → Validate (loop)
        report: PatentReport | None = None
        feedbacks: list[ValidationResult] | None = None
        last_review: list[ValidationResult] = []

        for review_round in range(1, self.review_max_iter + 1):
            logger.info("[Step 4/7] ReportWriterAgent (round %d/%d)",
                        review_round, self.review_max_iter)
            report = self.writer.run(
                clarified, research, analysis,
                previous_report=report, feedbacks=feedbacks,
            )

            logger.info("[Step 5+6/7] FactChecker + FormatValidator (parallel)")
            with ThreadPoolExecutor(max_workers=2) as ex:
                fact_future = ex.submit(self.fact_checker.run, report, research)
                fmt_future = ex.submit(self.format_validator.run, report)
                fact_result = fact_future.result()
                fmt_result = fmt_future.result()

            last_review = [fact_result, fmt_result]
            logger.info("  → Fact: pass=%s score=%.2f | Format: pass=%s score=%.2f",
                        fact_result.passed, fact_result.score,
                        fmt_result.passed, fmt_result.score)

            if fact_result.passed and fmt_result.passed:
                logger.info("[Orchestrator] All validations passed in round %d.", review_round)
                break

            feedbacks = last_review
            logger.info("[Orchestrator] Validations failed. Looping back to ReportWriter.")

        assert report is not None

        # 7) Output
        logger.info("[Step 7/7] ReportOutputAgent")
        paths = self.outputter.run(report, out_dir)

        logger.info("=" * 60)
        logger.info("[Orchestrator] DONE → %s", paths)
        logger.info("=" * 60)

        return {
            "clarified": clarified,
            "research": research,
            "analysis": analysis,
            "report": report,
            "validations": last_review,
            "paths": paths,
        }
