"""Anthropic 내장 웹 검색 도구 정의 + 결과 파싱 헬퍼."""
from __future__ import annotations

from typing import Any

from schemas import ResearchFinding


WEB_SEARCH_TOOL: dict[str, Any] = {
    "type": "web_search_20250305",
    "name": "web_search",
    "max_uses": 6,
}


def web_search(response: Any, query: str) -> list[ResearchFinding]:
    """Claude 응답에서 web_search_tool_result 블록들을 ResearchFinding 으로 변환."""
    findings: list[ResearchFinding] = []
    for block in getattr(response, "content", []):
        btype = getattr(block, "type", None)
        if btype != "web_search_tool_result":
            continue
        content = getattr(block, "content", None)
        if not isinstance(content, list):
            continue
        for item in content:
            itype = getattr(item, "type", None)
            if itype != "web_search_result":
                continue
            findings.append(
                ResearchFinding(
                    query=query,
                    title=getattr(item, "title", "") or "",
                    url=getattr(item, "url", None),
                    snippet=(getattr(item, "encrypted_content", "") or "")[:500]
                    or (getattr(item, "page_age", "") or ""),
                    relevance="medium",
                )
            )
    return findings
