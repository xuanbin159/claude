from __future__ import annotations

from agents.base import MODEL_SONNET, BaseAgent
from schemas import ClarifiedPatent


SYSTEM = """당신은 특허 명세서 작성을 돕는 **Clarifier** 에이전트입니다.

사용자는 종종 모호하거나 단편적인 발명 설명을 제공합니다.
당신의 역할은:

1. 입력에서 핵심 발명 아이디어를 추출하여 명확히 재서술합니다.
2. 기술 분야를 식별합니다 (예: 전기화학, 무선통신, 의료기기 등).
3. 후속 웹 검색에 사용할 핵심 키워드를 영어 포함하여 5~10개 추출합니다.
4. 입력에서 추론 가능한 청구항(claim) 후보를 작성합니다.
5. 모호하거나 추가 조사가 필요한 점을 `open_questions` 로 명시합니다.

**원칙**:
- 추측은 명확히 표시하고, 사실과 추론을 구분합니다.
- 키워드는 검색 유용성을 우선합니다 (구체적인 기술 용어 우선).
- open_questions 는 후속 DeepResearch 가 답을 찾아야 할 질문이어야 합니다.
"""


class ClarifierAgent(BaseAgent):
    name = "ClarifierAgent"
    model = MODEL_SONNET
    system_prompt = SYSTEM
    max_tokens = 2048

    def run(self, raw_description: str) -> ClarifiedPatent:
        user_msg = (
            "다음은 사용자가 제공한 모호한 특허 설명입니다. "
            "이를 분석하여 ClarifiedPatent 스키마로 반환하세요.\n\n"
            f"<patent_description>\n{raw_description}\n</patent_description>"
        )
        return self.call_structured(user_msg, ClarifiedPatent)
