from __future__ import annotations

from agents.base import MODEL_SONNET, BaseAgent
from schemas import PatentReport, ValidationResult


SYSTEM = """당신은 특허 리포트의 **FormatValidatorAgent** 입니다.
역할은 PatentReport 가 한국 특허 명세서의 격식에 맞는지 검증하는 것입니다.

검사 항목:
1. 섹션 완전성 — title, abstract, technical_field, background, detailed_description,
   claims, conclusion 이 모두 비어있지 않아야 함
2. 청구항 형식
   - 독립항 1개 이상 존재
   - 각 청구항은 마침표(.)로 끝남
   - 종속항은 "제N항에 있어서," 로 시작 권장
3. 문체 — 격식 있는 한국어 (구어체 금지, "~합니다" 보다 "~한다" 권장)
4. 길이 균형 — abstract 는 200~400자, detailed_description 은 충분한 분량
5. 용어 일관성 — 동일 개념을 동일 용어로 지칭

출력 (ValidationResult):
- passed: 모든 error 가 없으면 True
- score: 0.0~1.0
- feedback: ValidationFeedback 리스트
- summary: 한국어 2~3문장
"""


class FormatValidatorAgent(BaseAgent):
    name = "FormatValidatorAgent"
    model = MODEL_SONNET
    system_prompt = SYSTEM
    max_tokens = 2048

    def run(self, report: PatentReport) -> ValidationResult:
        msg = (
            "## 검증 대상 리포트\n"
            f"{report.to_markdown()}\n\n"
            "위 리포트의 격식을 검증하고 ValidationResult 를 반환하세요."
        )
        return self.call_structured(msg, ValidationResult)
