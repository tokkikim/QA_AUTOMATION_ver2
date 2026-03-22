# VeriFlow 파일럿 사용자 온보딩 가이드

> Phase 0 PoC — 5~10명 내부 파일럿 대상
> 목표: "기존 도구보다 편리하다" 70% 이상 달성

---

## 1. 시작하기 전에

### 필수 환경
- Python 3.11+
- Node.js 18+ (프론트엔드 실행 시)
- 인터넷 연결 (Playwright 브라우저 다운로드)

### 설치 (최초 1회)

```bash
cd C:/coding/QA_AUTOMATION_ver2/backend

# 가상환경 생성 및 활성화
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux

# 패키지 설치
pip install -r requirements.txt

# Playwright 브라우저 설치
playwright install chromium
```

---

## 2. 서버 실행

```bash
# 백엔드 API 서버 시작
cd C:/coding/QA_AUTOMATION_ver2/backend
uvicorn app.main:app --reload --port 8000
```

브라우저에서 확인: http://localhost:8000/docs (Swagger UI)

---

## 3. 빠른 시작: CLI로 데모 실행

서버 없이 CLI만으로 즉시 테스트할 수 있습니다.

```bash
cd C:/coding/QA_AUTOMATION_ver2/backend

# 사용 가능한 시나리오 목록 확인
python scripts/cli.py list

# 특정 시나리오 실행
python scripts/cli.py run --scenario example-text

# 브라우저 창을 보면서 실행 (headed 모드)
python scripts/cli.py run --scenario example-text --headed

# 비디오 녹화 + JSON 리포트 저장
python scripts/cli.py run --scenario example-click --video --report report.json

# 모든 데모 시나리오 한 번에 실행
python scripts/cli.py demo

# 데모 시나리오 3종 (이커머스/폼/네비게이션)
python scripts/demo_scenarios.py
```

---

## 4. API로 시나리오 생성 및 실행

### 4-1. 워크스페이스 생성

```bash
curl -X POST http://localhost:8000/api/workspaces \
  -H "Content-Type: application/json" \
  -d '{
    "name": "내 첫 번째 워크스페이스",
    "description": "파일럿 테스트용",
    "base_url": "https://example.com"
  }'
```

### 4-2. 시나리오 생성 (액션 + Assertion 포함)

```bash
curl -X POST http://localhost:8000/api/scenarios \
  -H "Content-Type: application/json" \
  -d '{
    "name": "로그인 페이지 텍스트 검증",
    "workspace_id": 1,
    "actions": [
      {"type": "navigate", "url": "https://example.com"},
      {"type": "wait", "timeout": 500}
    ],
    "assertions": [
      {
        "type": "is_visible",
        "selector": "h1",
        "expected": true,
        "description": "제목 요소 표시 확인"
      },
      {
        "type": "has_text",
        "selector": "h1",
        "expected": "Example Domain",
        "description": "제목 텍스트 확인"
      },
      {
        "type": "url_contains",
        "expected": "example.com",
        "description": "URL 확인"
      }
    ]
  }'
```

### 4-3. 시나리오 실행

```bash
# {id}는 생성 시 반환된 시나리오 ID
curl -X POST http://localhost:8000/api/scenarios/{id}/run
```

응답 예시:
```json
{
  "status": "success",
  "steps_passed": 2,
  "steps_failed": 0,
  "assertions_passed": 3,
  "assertions_failed": 0,
  "duration_ms": 3200,
  "assertion_results": [
    {
      "passed": true,
      "assertion_type": "is_visible",
      "description": "제목 요소 표시 확인"
    }
  ]
}
```

---

## 5. Assertion 타입 가이드

| 타입 | 설명 | 필수 필드 |
|------|------|-----------|
| `is_visible` | 요소 표시 여부 | `selector`, `expected` (true/false) |
| `has_text` | 텍스트 포함/일치 | `selector`, `expected` |
| `has_value` | 입력 필드 값 | `selector`, `expected` |
| `has_attribute` | HTML 속성 값 | `selector`, `attribute`, `expected` |
| `url_contains` | URL 포함 여부 | `expected` |
| `calculation` | 수식 계산 검증 | `expected` (dict 형태) |

### has_text 고급 사용법

```json
// 포함 여부 (기본)
{"type": "has_text", "selector": "h1", "expected": "도메인"}

// 완전 일치
{"type": "has_text", "selector": "h1", "expected": "equals:Example Domain"}

// 포함 여부 명시
{"type": "has_text", "selector": "h1", "expected": "contains:도메인"}
```

### calculation (비즈니스 로직 검증)

```json
{
  "type": "calculation",
  "expected": {
    "inputs": {
      "price": "#product-price",
      "discount": "#discount-rate"
    },
    "formula": "price * (1 - discount / 100)",
    "output_selector": "#final-price"
  },
  "tolerance": 1.0,
  "description": "할인가 계산 검증"
}
```

---

## 6. JSON 파일로 시나리오 관리

시나리오를 JSON 파일로 저장하면 버전 관리와 팀 공유가 쉽습니다.

`my_scenario.json`:
```json
{
  "name": "로그인 플로우 검증",
  "actions": [
    {"type": "navigate", "url": "https://myapp.com/login"},
    {"type": "type", "selector": "#email", "value": "test@example.com"},
    {"type": "type", "selector": "#password", "value": "password123"},
    {"type": "click", "selector": "#login-button"}
  ],
  "assertions": [
    {
      "type": "url_contains",
      "expected": "/dashboard",
      "description": "로그인 후 대시보드 이동 확인"
    },
    {
      "type": "is_visible",
      "selector": ".user-menu",
      "expected": true,
      "description": "사용자 메뉴 표시 확인"
    }
  ]
}
```

실행:
```bash
python scripts/cli.py file my_scenario.json --video --report result.json
```

---

## 7. CI/CD 연동 (GitHub Actions 예시)

```yaml
# .github/workflows/qa.yml
name: VeriFlow QA

on: [push, pull_request]

jobs:
  qa-test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - name: Install dependencies
        run: |
          cd backend
          pip install -r requirements.txt
          playwright install chromium
      - name: Run QA scenarios
        run: |
          cd backend
          python scripts/cli.py demo
      - name: Upload artifacts
        uses: actions/upload-artifact@v4
        if: always()
        with:
          name: qa-reports
          path: |
            backend/screenshots/
            backend/videos/
```

---

## 8. 파일럿 피드백 가이드

Phase 0 PoC 목표 달성 여부를 측정하기 위해 아래 항목을 평가해주세요.

### 평가 기준 (7점 척도)

1. **설치 용이성**: 처음 설치 시 어려움이 있었나요?
2. **시나리오 작성 편의성**: JSON/API로 시나리오 작성이 편리한가요?
3. **Assertion 다양성**: 필요한 검증 타입이 충분히 제공되나요?
4. **결과 리포트 명확성**: 실패 원인 파악이 쉬운가요?
5. **기존 도구 대비 편의성**: Selenium/Cypress보다 편리한가요?

### 피드백 채널

- GitHub Issues: 버그 리포트 및 기능 요청
- 내부 Slack: `#veriflow-pilot`
- 직접 인터뷰: 매주 금요일 오후

---

## 9. 알려진 제약사항 (Phase 0)

| 제약 | 현황 | Phase 1 계획 |
|------|------|--------------|
| 브라우저 | Chromium만 지원 | Firefox, Safari 추가 |
| 셀렉터 | CSS/XPath (수동) | JS 자동 캡처 |
| 화면 스트리밍 | WebSocket 기본 구현 | 실시간 UI 대시보드 |
| 자기 치유 | 미구현 | UI Identity Card 기반 |
| 모바일 | 미지원 | Phase 2에서 Android |

---

## 10. 트러블슈팅

### Playwright 브라우저 실행 오류
```bash
playwright install chromium
# 또는
python -m playwright install
```

### 포트 충돌 (8000번)
```bash
# 다른 포트 사용
uvicorn app.main:app --port 8080
```

### Windows에서 asyncio 오류
```python
# Python 3.10+ 는 자동 해결
# 구버전이라면 scripts 실행 전:
import asyncio
asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
```

### 스크린샷/비디오 저장 위치
- 스크린샷: `backend/screenshots/`
- 비디오: `backend/videos/`

---

*VeriFlow Phase 0 PoC — 2026년 3월*
