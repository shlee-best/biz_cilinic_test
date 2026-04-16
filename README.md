# 경영진단·현장클리닉 AI 코파일럿 (biz-clinic)

소상공인·중소기업을 위한 **멀티에이전트 AI 경영진단 시스템**.
현장클리닉 전문가(경영지도사)가 실제 기업 진단에 즉시 활용할 수 있도록 설계되었습니다.

## 핵심 특징

- **8영역 × 48문항** 설문: 전략 · 시장/고객 · 제품/서비스 · 마케팅 · 영업 · 운영 · 재무 · 조직/인사
- **멀티에이전트 크로스체크**: 진단(Gemini Pro) → 비판(OpenAI) → BM분석(Gemini) → 처방(Gemini) 에이전트가 협업하여 환각 최소화
- **병목 자동 탐지 (TOC 하이브리드)**: 내부/외부 z-score + 영역 의존성 그래프
- **BM 차별화 카드**: 매출 구조, 반복매출, 차별요소, 확장성, 리스크
- **벤치마킹**: 업종별 공개데이터 시드 + 누적 기여로 퍼센타일 비교
- **3단 처방**: 즉시(0~7일) · 단기(30일) · 중기(90일)
- **수익화**: Free → Pro(₩29,000) → Consulting → Enterprise

## 빠른 시작

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env   # API 키 입력
streamlit run app/main.py
```

## 디렉토리

```
app/
  main.py           Streamlit 진입
  pages/            입력·결과·리포트·관리자 페이지
  core/             도메인(schema, scoring, bottleneck, benchmark, 프롬프트)
  agents/           진단·비판·BM·처방·Coordinator
  llm/              Gemini·OpenAI 클라이언트, 라우터
  data/             SQLite DB + 저장소 + 벤치마크 시드
  services/         정부지원, 결제, PowerBI 내보내기
  ui/               컴포넌트, 테마
tests/
  golden/           업종별 픽스처
```

## 테스트

```bash
pytest                                # 단위 + 스키마 + 골든
pytest tests/test_scoring.py -v       # 결정론 점수
pytest tests/test_agents_eval.py -v   # LLM-as-judge (API 키 필요)
```

## 로드맵

- **Phase 1** MVP: 8영역 설문, 단일 진단, 레이더, 병목카드, SQLite 영속 ← 현재
- **Phase 2** 멀티에이전트 + BM + 3단 처방 + 골든 테스트
- **Phase 3** 벤치마크 + Toss 결제 + PDF + 지원사업 RSS
- **Phase 4** FastAPI + Next.js 분리 (수요 발생 시)

## 라이선스

내부 컨설팅용 프로젝트. 외부 배포 전 별도 라이선스 지정.
