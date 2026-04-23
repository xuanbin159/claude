from __future__ import annotations

from agents.base import MODEL_OPUS, BaseAgent
from schemas import ClarifiedPatent, PatentAnalysis, ResearchResult


SYSTEM = """당신은 특허 분석 전문가 **AnalysisAgent** 입니다.
정제된 발명 설명과 선행기술 조사 결과를 바탕으로 다음을 도출합니다:

1. invention_core — 발명의 핵심을 1~2문단으로 명확하게 기술
2. problem_solved — 해결하려는 기술적 과제
3. technical_solution — 어떤 기술적 수단으로 해결하는가
4. novelty_points — 신규성 포인트 (구체적인 항목 리스트)
5. differentiators_vs_prior_art — 선행기술 대비 차별점
6. potential_applications — 잠재적 응용 분야
7. structured_claims — 정형화된 청구항 (독립항 1개 + 종속항 3~5개)

원칙:
- 청구항은 "...을 포함하는 ...장치." / "...하는 단계를 포함하는 ...방법." 형식.
- 각 항목은 사실 기반이며 출처가 prior_art_summary 인 경우 명시.
"""


class AnalysisAgent(BaseAgent):
    name = "AnalysisAgent"
    model = MODEL_OPUS
    system_prompt = SYSTEM
    max_tokens = 4096

    def run(
        self, clarified: ClarifiedPatent, research: ResearchResult
    ) -> PatentAnalysis:
        kw = ", ".join(clarified.keywords)
        msg = (
            f"## 정제된 발명\n"
            f"- 제목: {clarified.title}\n"
            f"- 기술 분야: {clarified.technical_field}\n"
            f"- 요약: {clarified.summary}\n"
            f"- 키워드: {kw}\n"
            f"- 추론 청구항 후보:\n"
            + "\n".join(f"  * {c}" for c in clarified.inferred_claims)
            + "\n\n## 선행기술 조사 결과\n"
            f"- 검색 반복: {research.iterations}\n"
            f"- coverage_score: {research.coverage_score}\n"
            f"- 요약:\n{research.prior_art_summary}\n\n"
            "위 정보를 바탕으로 PatentAnalysis 스키마를 채워서 반환하세요."
        )
        return self.call_structured(msg, PatentAnalysis)
