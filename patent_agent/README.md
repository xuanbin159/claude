# Patent Deep-Research Agent System

불명확한 특허 설명을 입력받아, 다중 에이전트 협업으로 표준 특허 리포트를 자동 생성하는 시스템입니다.

## 아키텍처

7개의 전문 에이전트가 **Orchestrator** 의 제어 하에 협업합니다.

```
[입력: 불명확한 특허 설명]
        ↓
  ① Clarifier         — 모호점 식별, 핵심 키워드/청구항 추출
        ↓
  ② DeepResearch ←──┐ 웹 검색 + 선행기술 조사 (자체 평가 후 재검색 루프)
        ↓           │
   (충분한가?) ─────┘
        ↓
  ③ Analysis          — 발명의 핵심, 청구항 구조, 차별점 분석
        ↓
  ④ ReportWriter      — 표준 특허 리포트 초안 작성
        ↓
  ⑤ FactChecker  ┐    병렬 검증
  ⑥ FormatValidator  ┘
        ↓
   (통과?) ─── No → ④로 피드백 루프 (최대 3회)
        ↓ Yes
  ⑦ ReportOutput      — Markdown / JSON 파일로 저장
```

## 에이전트 구성

| 에이전트 | 책임 | 모델 |
|---------|------|------|
| ClarifierAgent | 모호한 설명 정제, 핵심 키워드/기술분야 추출 | Sonnet 4.6 |
| DeepResearchAgent | 반복 웹 검색으로 선행기술/관련 특허 조사 | Opus 4.7 |
| AnalysisAgent | 발명의 핵심, 청구항 구조, 차별점 분석 | Opus 4.7 |
| ReportWriterAgent | 표준 특허 리포트 초안 작성 | Sonnet 4.6 |
| FactCheckerAgent | 사실성·논리적 일관성·인용 검증 | Opus 4.7 |
| FormatValidatorAgent | 격식·섹션 구성·용어 사용 검증 | Sonnet 4.6 |
| ReportOutputAgent | 최종 리포트 파일 출력 (MD/JSON) | Sonnet 4.6 |

## 설치

```bash
cd patent_agent
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # ANTHROPIC_API_KEY 설정
```

## 실행

```bash
# 샘플 입력으로 실행
python main.py --input examples/sample_input.txt

# 직접 입력
python main.py --text "어떤 새로운 배터리 기술인데, 그래핀을 쓴다고 들었음. 충전이 빠르다고 함."

# 출력 디렉토리 지정
python main.py --input examples/sample_input.txt --out output/
```

출력물:
- `output/<patent_id>.md` — Markdown 리포트
- `output/<patent_id>.json` — 구조화 데이터 (JSON)

## 주요 기술 포인트

- **Prompt Caching** — 시스템 프롬프트와 도구 정의에 `cache_control` 적용
- **Structured Output** — Pydantic 스키마 기반 에이전트 간 타입 안정 데이터 전달
- **Iterative Refinement** — FactChecker / FormatValidator 가 통과시킬 때까지 ReportWriter 재호출
- **Deep Research Loop** — DeepResearchAgent 가 자체 평가 후 부족한 부분을 추가 검색
- **Anthropic Web Search Tool** — `web_search_20250305` 내장 도구 사용
