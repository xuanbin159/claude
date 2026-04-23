from __future__ import annotations

import logging
from pathlib import Path

from agents.base import MODEL_HAIKU, BaseAgent
from schemas import PatentReport
from tools import save_report

logger = logging.getLogger(__name__)


SYSTEM = """당신은 **ReportOutputAgent** 입니다.
검증을 통과한 PatentReport 를 받아 최종 publication-ready 형태로 정돈합니다.
주요 역할:
1. 마지막 한 번 더 가벼운 윤문 (오타, 어색한 표현)
2. 최종 patent_id 와 title 확정
3. 메타데이터 일관성 확인

출력은 PatentReport 스키마 그대로 반환합니다.
"""


class ReportOutputAgent(BaseAgent):
    """검증을 통과한 리포트를 최종 정돈하고 파일로 저장."""

    name = "ReportOutputAgent"
    model = MODEL_HAIKU
    system_prompt = SYSTEM
    max_tokens = 8192

    def run(self, report: PatentReport, out_dir: str | Path) -> dict[str, Path]:
        # 리포트 자체를 그대로 저장 (LLM 윤문은 옵션, 비용 절감을 위해 생략 가능)
        # 필요 시 polished = self.call_structured(...) 로 한 번 더 다듬을 수 있음
        paths = save_report(report, out_dir)
        logger.info("[ReportOutput] saved: %s", paths)
        return paths
