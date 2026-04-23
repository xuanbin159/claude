#!/usr/bin/env python3
"""Patent Deep-Research Agent System — CLI 진입점.

Usage:
    python main.py --input examples/sample_input.txt
    python main.py --text "어떤 새로운 배터리 기술인데, 그래핀을 쓴다고 들었음."
    python main.py --input examples/sample_input.txt --out output/ --verbose
"""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from dotenv import load_dotenv

from orchestrator import PatentReportOrchestrator


def _setup_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%H:%M:%S",
    )
    # 외부 라이브러리 로그 억제
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("anthropic").setLevel(logging.WARNING)


def _read_input(args: argparse.Namespace) -> str:
    if args.text:
        return args.text
    if args.input:
        return Path(args.input).read_text(encoding="utf-8")
    if not sys.stdin.isatty():
        return sys.stdin.read()
    raise SystemExit("입력이 없습니다. --input <file> 또는 --text \"...\" 를 사용하세요.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Patent Deep-Research Agent System")
    parser.add_argument("--input", "-i", help="모호한 특허 설명이 담긴 파일 경로")
    parser.add_argument("--text", "-t", help="모호한 특허 설명을 직접 전달")
    parser.add_argument("--out", "-o", default="output", help="리포트 출력 디렉토리")
    parser.add_argument("--verbose", "-v", action="store_true", help="DEBUG 로그")
    args = parser.parse_args()

    load_dotenv()
    _setup_logging(args.verbose)

    raw = _read_input(args).strip()
    if not raw:
        raise SystemExit("입력 텍스트가 비어있습니다.")

    print(f"\n[INPUT]\n{raw}\n")
    print("=" * 60)

    orchestrator = PatentReportOrchestrator()
    result = orchestrator.run(raw, out_dir=args.out)

    print()
    print("=" * 60)
    print("[OUTPUT FILES]")
    for fmt, path in result["paths"].items():
        print(f"  - {fmt:>8s}: {path}")
    print("=" * 60)
    return 0


if __name__ == "__main__":
    sys.exit(main())
