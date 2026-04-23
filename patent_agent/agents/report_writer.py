from __future__ import annotations

import hashlib
import re
from datetime import datetime

from agents.base import MODEL_SONNET, BaseAgent
from schemas import (
    ClarifiedPatent,
    PatentAnalysis,
    PatentReport,
    ResearchResult,
    ValidationResult,
)


SYSTEM = """당신은 특허 명세서를 작성하는 **ReportWriterAgent** 입니다.
한국 특허청 명세서 격식에 맞춰 다음 섹션을 작성합니다:

- title — 발명의 명칭
- abstract — 요약 (200~400자)
- technical_field — 기술 분야
- background — 배경 기술 (선행기술 포함)
- detailed_description — 발명의 상세한 설명
- claims — 청구항 (독립항 + 종속항, 각 항목은 마침표로 끝남)
- drawings_description — 도면의 간단한 설명 (없으면 빈 문자열)
- conclusion — 결론
- references — 참고문헌 목록 (URL 또는 제목)

원칙:
- 격식 있는 한국어 (특허 문체) 를 사용합니다.
- 청구항은 명확하고 단일한 발명 사상을 기술합니다.
- 사실에 기반하며, 추측은 표현을 완화합니다 ("~할 수 있다").
- 이전 검증 피드백이 주어지면 모두 반영합니다.
"""


class ReportWriterAgent(BaseAgent):
    name = "ReportWriterAgent"
    model = MODEL_SONNET
    system_prompt = SYSTEM
    max_tokens = 8192

    def run(
        self,
        clarified: ClarifiedPatent,
        research: ResearchResult,
        analysis: PatentAnalysis,
        previous_report: PatentReport | None = None,
        feedbacks: list[ValidationResult] | None = None,
    ) -> PatentReport:
        patent_id = self._make_patent_id(clarified.title)

        msg = self._build_prompt(
            patent_id, clarified, research, analysis, previous_report, feedbacks
        )
        report = self.call_structured(msg, PatentReport, max_tokens=self.max_tokens)
        # patent_id 는 생성된 값으로 보장
        report.patent_id = patent_id
        return report

    @staticmethod
    def _make_patent_id(title: str) -> str:
        slug = re.sub(r"[^a-zA-Z0-9가-힣]+", "-", title).strip("-")[:40] or "patent"
        ts = datetime.utcnow().strftime("%Y%m%d")
        digest = hashlib.sha1(title.encode("utf-8")).hexdigest()[:6]
        return f"{slug}-{ts}-{digest}"

    @staticmethod
    def _build_prompt(
        patent_id: str,
        clarified: ClarifiedPatent,
        research: ResearchResult,
        analysis: PatentAnalysis,
        previous_report: PatentReport | None,
        feedbacks: list[ValidationResult] | None,
    ) -> str:
        parts: list[str] = []
        parts.append(f"## 메타\n- patent_id: {patent_id}\n")
        parts.append(
            f"## 정제된 발명\n- 제목: {clarified.title}\n- 기술 분야: {clarified.technical_field}\n"
            f"- 요약: {clarified.summary}\n"
        )
        parts.append(
            f"## 선행기술 조사 요약\n{research.prior_art_summary}\n"
            f"(검색 반복={research.iterations}, coverage={research.coverage_score:.2f})\n"
        )
        parts.append(
            f"## 분석 결과\n- 발명의 핵심: {analysis.invention_core}\n"
            f"- 해결 과제: {analysis.problem_solved}\n"
            f"- 기술적 해결수단: {analysis.technical_solution}\n"
            f"- 신규성 포인트:\n" + "\n".join(f"  * {p}" for p in analysis.novelty_points) + "\n"
            f"- 차별점:\n" + "\n".join(f"  * {d}" for d in analysis.differentiators_vs_prior_art) + "\n"
            f"- 응용 분야:\n" + "\n".join(f"  * {a}" for a in analysis.potential_applications) + "\n"
            f"- 정형화된 청구항:\n" + "\n".join(f"  * {c}" for c in analysis.structured_claims) + "\n"
        )

        if previous_report and feedbacks:
            parts.append("## 이전 초안 (수정 대상)")
            parts.append(previous_report.to_markdown())
            parts.append("\n## 검증 피드백 (반드시 모두 반영)")
            for fb in feedbacks:
                parts.append(f"### {('통과' if fb.passed else '실패')} (score={fb.score:.2f})")
                parts.append(f"요약: {fb.summary}")
                for item in fb.feedback:
                    parts.append(
                        f"- [{item.severity.upper()}] @ {item.location}: "
                        f"{item.issue} → 제안: {item.suggestion}"
                    )

        parts.append(
            "\n위 정보를 바탕으로 PatentReport 스키마를 작성해서 반환하세요. "
            "참고문헌 목록 references 에는 prior_art_summary 에서 언급된 자료들을 포함하세요."
        )
        return "\n".join(parts)
