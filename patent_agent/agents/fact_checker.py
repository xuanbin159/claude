from __future__ import annotations

from agents.base import MODEL_OPUS, BaseAgent
from schemas import PatentReport, ResearchResult, ValidationResult


SYSTEM = """당신은 특허 리포트의 **FactCheckerAgent** 입니다.
역할은 작성된 PatentReport 의 사실성과 논리적 일관성을 검증하는 것입니다.

검사 항목:
1. 배경 기술의 사실성 — prior_art_summary 와 모순되지 않는가
2. 청구항 간 일관성 — 종속항이 독립항을 적절히 한정하는가
3. 발명 내용과 청구항의 정합성 — detailed_description 이 claims 를 뒷받침하는가
4. 과장 표현 — 입증되지 않은 우월성 주장이 있는가
5. 인용 정확성 — references 에 있는 자료가 실제로 본문에 사용되었는가

출력 (ValidationResult):
- passed: 모든 critical 항목이 OK 면 True
- score: 0.0~1.0 종합 점수 (>=0.85 면 통과 권장)
- feedback: 발견된 모든 문제를 ValidationFeedback 리스트로
- summary: 한국어 2~3문장 요약

severity:
- error: 반드시 수정 필요 (사실 오류, 청구항 불일치)
- warning: 개선 권장 (과장 표현, 모호한 진술)
- info: 참고 사항
"""


class FactCheckerAgent(BaseAgent):
    name = "FactCheckerAgent"
    model = MODEL_OPUS
    system_prompt = SYSTEM
    max_tokens = 3072

    def run(self, report: PatentReport, research: ResearchResult) -> ValidationResult:
        msg = (
            "## 검증 대상 리포트\n"
            f"{report.to_markdown()}\n\n"
            "## 사실 근거 (prior_art_summary)\n"
            f"{research.prior_art_summary}\n\n"
            "위 리포트를 검증하고 ValidationResult 를 반환하세요."
        )
        return self.call_structured(msg, ValidationResult)
