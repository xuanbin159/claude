from __future__ import annotations

import logging
import os

from agents.base import MODEL_OPUS, BaseAgent
from schemas import ClarifiedPatent, ResearchFinding, ResearchResult
from tools import WEB_SEARCH_TOOL, web_search

logger = logging.getLogger(__name__)


SYSTEM_SEARCH = """당신은 **DeepResearch** 에이전트입니다.
주어진 특허 키워드와 open question 들에 대해 `web_search` 도구를 호출하여
선행기술(prior art), 유사 특허, 관련 학술 자료를 조사합니다.

원칙:
- 한 번에 여러 개의 다양한 쿼리를 시도합니다 (영어/한국어, 일반/구체).
- 결과가 부족하면 키워드를 변형하여 재검색합니다.
- 각 검색 후 자체 평가를 수행합니다.
"""


SYSTEM_EVAL = """당신은 리서치 결과를 평가하는 **Coverage Evaluator** 입니다.
지금까지 수집된 검색 결과가 특허 리포트 작성에 충분한지 평가하고,
0.0~1.0 사이의 coverage_score 와 prior_art_summary, remaining_gaps 를 작성합니다.

원칙:
- coverage_score >= 0.75 면 충분으로 간주.
- remaining_gaps 가 비어있으면 추가 검색 불필요.
- prior_art_summary 는 한국어로 3~6문장 작성.
"""


class DeepResearchAgent(BaseAgent):
    """반복적 웹 검색 + 자체 평가 루프."""

    name = "DeepResearchAgent"
    model = MODEL_OPUS
    system_prompt = SYSTEM_SEARCH
    max_tokens = 4096

    def __init__(self, *args, max_iterations: int | None = None, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.max_iterations = max_iterations or int(
            os.getenv("PATENT_AGENT_RESEARCH_MAX_ITER", "4")
        )

    def run(self, clarified: ClarifiedPatent) -> ResearchResult:
        result = ResearchResult()
        gaps = list(clarified.open_questions) or [
            f"{clarified.title} 에 대한 선행기술 및 유사 특허"
        ]
        keywords = clarified.keywords

        for it in range(1, self.max_iterations + 1):
            result.iterations = it
            logger.info("[DeepResearch] iteration %d/%d", it, self.max_iterations)

            search_prompt = self._build_search_prompt(clarified, keywords, gaps, it)
            response = self.call(search_prompt, tools=[WEB_SEARCH_TOOL])

            new_findings = self._collect_findings(response, gaps[0] if gaps else "")
            result.findings.extend(new_findings)
            logger.info("[DeepResearch] +%d findings (total=%d)",
                        len(new_findings), len(result.findings))

            evaluator = _CoverageEvaluator(client=self.client)
            evaluation = evaluator.evaluate(clarified, result)
            result.coverage_score = evaluation.coverage_score
            result.prior_art_summary = evaluation.prior_art_summary
            result.remaining_gaps = evaluation.remaining_gaps

            if result.coverage_score >= 0.75 or not result.remaining_gaps:
                logger.info("[DeepResearch] coverage sufficient: %.2f", result.coverage_score)
                break

            gaps = result.remaining_gaps

        return result

    @staticmethod
    def _build_search_prompt(
        clarified: ClarifiedPatent,
        keywords: list[str],
        gaps: list[str],
        iteration: int,
    ) -> str:
        kw = ", ".join(keywords)
        gap_list = "\n".join(f"- {g}" for g in gaps)
        return (
            f"[Iteration {iteration}]\n"
            f"발명 주제: {clarified.title}\n"
            f"기술 분야: {clarified.technical_field}\n"
            f"키워드: {kw}\n\n"
            f"다음 질문들에 대한 답을 찾기 위해 web_search 도구를 사용하세요:\n"
            f"{gap_list}\n\n"
            f"검색이 끝나면 핵심 발견을 한국어로 3~5문장으로 요약하세요."
        )

    @staticmethod
    def _collect_findings(response, query_label: str) -> list[ResearchFinding]:
        return web_search(response, query_label)


class _CoverageEvaluator(BaseAgent):
    name = "CoverageEvaluator"
    model = MODEL_OPUS
    system_prompt = SYSTEM_EVAL
    max_tokens = 2048

    def evaluate(
        self, clarified: ClarifiedPatent, partial: ResearchResult
    ) -> ResearchResult:
        findings_text = "\n".join(
            f"- ({f.relevance}) {f.title} :: {f.snippet[:200]}"
            for f in partial.findings[-30:]
        ) or "(아직 결과 없음)"
        msg = (
            f"발명: {clarified.title}\n"
            f"기술 분야: {clarified.technical_field}\n"
            f"open_questions:\n"
            + "\n".join(f"- {q}" for q in clarified.open_questions)
            + f"\n\n현재 수집된 검색 결과 ({len(partial.findings)}건):\n{findings_text}\n\n"
            "이 정보로 특허 리포트를 작성할 수 있는지 평가하고 ResearchResult 를 반환하세요. "
            "(findings 필드는 비워두고, coverage_score / prior_art_summary / remaining_gaps 만 채우세요.)"
        )
        eval_result = self.call_structured(msg, ResearchResult)
        return eval_result
