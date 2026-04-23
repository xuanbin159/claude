from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class ClarifiedPatent(BaseModel):
    """ClarifierAgent 의 정제 결과."""

    title: str = Field(..., description="추정 발명 명칭")
    technical_field: str = Field(..., description="기술 분야 (예: 전기화학, 무선통신)")
    summary: str = Field(..., description="3~5문장의 명확한 요약")
    keywords: list[str] = Field(default_factory=list, description="검색용 핵심 키워드 (영어 포함)")
    inferred_claims: list[str] = Field(
        default_factory=list, description="입력으로부터 추론한 청구항 후보"
    )
    open_questions: list[str] = Field(
        default_factory=list, description="추가 조사가 필요한 모호한 점"
    )


class ResearchFinding(BaseModel):
    """단일 검색 결과 항목."""

    query: str
    title: str
    url: str | None = None
    snippet: str
    relevance: Literal["high", "medium", "low"] = "medium"


class ResearchResult(BaseModel):
    """DeepResearchAgent 의 누적 결과."""

    iterations: int = 0
    findings: list[ResearchFinding] = Field(default_factory=list)
    prior_art_summary: str = ""
    coverage_score: float = Field(0.0, ge=0.0, le=1.0, description="조사 충분도 (자체 평가)")
    remaining_gaps: list[str] = Field(default_factory=list)


class PatentAnalysis(BaseModel):
    """AnalysisAgent 의 분석 결과."""

    invention_core: str = Field(..., description="발명의 핵심 (1~2문단)")
    problem_solved: str
    technical_solution: str
    novelty_points: list[str]
    differentiators_vs_prior_art: list[str]
    potential_applications: list[str]
    structured_claims: list[str] = Field(
        default_factory=list, description="정형화된 청구항 (독립항 + 종속항)"
    )


class PatentReport(BaseModel):
    """ReportWriterAgent 의 최종 리포트 (구조화)."""

    patent_id: str = Field(..., description="고유 식별자 (파일명에 사용)")
    title: str
    abstract: str = Field(..., description="요약")
    technical_field: str
    background: str
    detailed_description: str
    claims: list[str]
    drawings_description: str = ""
    conclusion: str
    references: list[str] = Field(default_factory=list)
    generated_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat() + "Z")

    def to_markdown(self) -> str:
        lines: list[str] = []
        lines.append(f"# {self.title}")
        lines.append("")
        lines.append(f"**Patent ID:** `{self.patent_id}`  ")
        lines.append(f"**Technical Field:** {self.technical_field}  ")
        lines.append(f"**Generated:** {self.generated_at}")
        lines.append("")
        lines.append("## 요약 (Abstract)")
        lines.append(self.abstract)
        lines.append("")
        lines.append("## 배경 기술 (Background)")
        lines.append(self.background)
        lines.append("")
        lines.append("## 발명의 상세한 설명 (Detailed Description)")
        lines.append(self.detailed_description)
        lines.append("")
        lines.append("## 청구항 (Claims)")
        for i, claim in enumerate(self.claims, 1):
            lines.append(f"{i}. {claim}")
        lines.append("")
        if self.drawings_description:
            lines.append("## 도면의 간단한 설명 (Brief Description of Drawings)")
            lines.append(self.drawings_description)
            lines.append("")
        lines.append("## 결론 (Conclusion)")
        lines.append(self.conclusion)
        lines.append("")
        if self.references:
            lines.append("## 참고문헌 (References)")
            for ref in self.references:
                lines.append(f"- {ref}")
        return "\n".join(lines)


class ValidationFeedback(BaseModel):
    """검증 에이전트의 단일 피드백 항목."""

    severity: Literal["error", "warning", "info"]
    location: str = Field(..., description="문제가 있는 섹션/청구항 등 위치")
    issue: str
    suggestion: str


class ValidationResult(BaseModel):
    """FactChecker / FormatValidator 의 검증 결과."""

    passed: bool
    score: float = Field(0.0, ge=0.0, le=1.0)
    feedback: list[ValidationFeedback] = Field(default_factory=list)
    summary: str = ""

    def has_errors(self) -> bool:
        return any(f.severity == "error" for f in self.feedback)
