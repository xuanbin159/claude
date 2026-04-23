from __future__ import annotations

import json
from pathlib import Path

from schemas import PatentReport


def save_report(report: PatentReport, out_dir: str | Path) -> dict[str, Path]:
    """리포트를 Markdown / JSON 두 형식으로 저장."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    md_path = out / f"{report.patent_id}.md"
    json_path = out / f"{report.patent_id}.json"
    md_path.write_text(report.to_markdown(), encoding="utf-8")
    json_path.write_text(
        json.dumps(report.model_dump(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return {"markdown": md_path, "json": json_path}
