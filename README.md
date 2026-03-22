# VeriFlow - 차세대 웹 QA 자동화 플랫폼

![Phase](https://img.shields.io/badge/Phase-0%20(PoC)-blue)
![Python](https://img.shields.io/badge/Python-3.11+-green)
![FastAPI](https://img.shields.io/badge/FastAPI-0.109-teal)
![Playwright](https://img.shields.io/badge/Playwright-1.41-orange)

**"100% 자동화의 환상"이 아닌 "80% 시간 절약의 현실"을 제공합니다.**

---

## 📋 프로젝트 개요

VeriFlow는 **UI 변경 대응 시간을 80% 단축**하는 웹 QA 자동화 플랫폼입니다.

### 핵심 가치
- ✅ **Assisted Self-Healing**: 사람 + AI 협업으로 UI 변경에 빠르게 대응
- ✅ **Logic-First Validation**: UI 검증을 넘어 비즈니스 로직 무결성 검증
- ✅ **No-Code Interface**: 코딩 없이 시나리오 작성 가능
- ✅ **Local-First**: 보안 폐쇄망 환경에서도 완벽 동작

---

## 🏗️ 현재 Phase: Phase 0 (PoC - 2개월)

### 목표
- ✅ 핵심 가치 검증
- ✅ 5~10명 파일럿 사용자 확보
- ✅ 기본 레코딩/재생 성공률 90% 달성

### 주요 기능 (Phase 0)
1. ✅ 프로젝트 구조 초기화
2. ⏳ Playwright 기반 웹 레코딩 엔진
3. ⏳ WebSocket 화면 스트리밍
4. ⏳ 기본 Assertion (존재, 텍스트, 속성)
5. ⏳ 워크스페이스 기본 관리

---

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+ (Frontend 개발 시)

### Backend Setup

```bash
# 1. 프로젝트 클론
cd QA_AUTOMATION_ver2

# 2. Python 가상환경 생성
cd backend
python -m venv venv

# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate

# 3. 의존성 설치
pip install -r requirements.txt

# 4. Playwright 브라우저 설치
playwright install chromium

# 5. 환경 변수 설정
cp .env.example .env
# .env 파일을 열어서 필요한 값 수정

# 6. 서버 실행
python -m app.main
# 또는
uvicorn app.main:app --reload
```

서버가 시작되면:
- API: http://localhost:8000
- API 문서: http://localhost:8000/docs
- Health Check: http://localhost:8000/health

---

## 📁 프로젝트 구조

```
QA_AUTOMATION_ver2/
├── backend/                    # Python FastAPI Backend
│   ├── app/
│   │   ├── api/               # API 라우트
│   │   │   └── routes/
│   │   ├── core/              # 핵심 설정
│   │   │   ├── config.py      # 환경 설정
│   │   │   └── database.py    # DB 설정
│   │   ├── engines/           # 자동화 엔진
│   │   │   ├── recorder.py    # Playwright 레코딩
│   │   │   ├── player.py      # 재생 엔진
│   │   │   └── identity.py    # UI Identity Card
│   │   ├── models/            # 데이터 모델
│   │   │   └── schemas.py     # Pydantic 스키마
│   │   └── main.py            # FastAPI 앱
│   ├── tests/                 # 테스트
│   ├── requirements.txt
│   └── pyproject.toml
├── frontend/                   # React Frontend (Phase 1)
├── docs/                      # 문서
│   └── qa automation.md       # 기획서
└── README.md
```

---

## 🛠️ 기술 스택

### Backend
- **Framework**: FastAPI 0.109
- **Language**: Python 3.11+
- **Database**: SQLite (로컬) → PostgreSQL (Phase 2)
- **Automation**: Playwright 1.41
- **WebSocket**: python-socketio
- **ORM**: SQLAlchemy 2.0 (비동기)

### Frontend (Phase 1 예정)
- **Framework**: React 18 + TypeScript
- **State**: Zustand
- **UI**: shadcn/ui (Radix UI)
- **Flow Chart**: ReactFlow

---

## 📊 개발 로드맵

### ✅ Phase 0: PoC (2개월) - **현재 진행 중**
| 주차 | 작업 | 상태 |
|-----|------|------|
| 1-2주 | 프로젝트 셋업 및 Playwright 통합 | ✅ 완료 |
| 3-4주 | 레코딩 엔진 개발 | ⏳ 진행 중 |
| 5-6주 | 재생 엔진 및 기본 Assertion | 📅 예정 |
| 7-8주 | 워크스페이스 기본 관리 | 📅 예정 |

### 🎯 Phase 1: Web MVP (4개월)
- UI Identity Card (Assisted Self-Healing)
- 비즈니스 로직 검증 v1
- CI/CD 연동
- 블랙박스 리포트

### 🚀 Phase 2+: 고급 기능 및 확장
- Visual Perception (이미지 매칭)
- Mobile/Desktop 지원
- RBAC 및 대시보드

---

## 🧪 테스트

```bash
# 전체 테스트 실행
pytest

# 커버리지 포함
pytest --cov=app --cov-report=html

# 특정 테스트만 실행
pytest tests/test_recorder.py -v
```

---

## 📚 API 문서

서버 실행 후 자동 생성되는 Swagger UI에서 확인:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### 주요 엔드포인트 (Phase 0)

```http
# Health Check
GET /health

# 워크스페이스
POST   /api/workspaces          # 워크스페이스 생성
GET    /api/workspaces          # 워크스페이스 목록
GET    /api/workspaces/{id}     # 워크스페이스 조회

# 시나리오
POST   /api/scenarios           # 시나리오 생성
GET    /api/scenarios           # 시나리오 목록
POST   /api/scenarios/{id}/run  # 시나리오 실행

# 레코딩
POST   /api/recorder/start      # 레코딩 시작
POST   /api/recorder/stop       # 레코딩 중지
WS     /ws/recorder             # WebSocket 스트리밍
```

---

## 🤝 기여 가이드

Phase 0는 코어 팀만 개발 중입니다. Phase 1부터 외부 기여 받을 예정입니다.

### 개발 환경 설정
1. Fork & Clone
2. 가상환경 생성 및 의존성 설치
3. Pre-commit hooks 설정 (예정)
4. 브랜치 생성: `feature/your-feature-name`
5. 테스트 작성 및 실행
6. Pull Request

---

## 📝 라이선스

MIT License (예정)

---

## 📞 문의

- 이슈: [GitHub Issues](https://github.com/your-org/veriflow/issues)
- 이메일: veriflow@example.com

---

## 🎯 성공 지표 (Phase 0)

- [ ] 5~10명 파일럿 사용자 확보
- [ ] 기본 시나리오 3개 작성 가능
- [ ] 재생 성공률 90% 이상
- [ ] "기존 도구보다 편리" 피드백 70% 이상

---

**"VeriFlow는 QA 엔지니어의 반복 작업을 줄이고, 더 중요한 전략적 테스트 설계에 집중할 수 있도록 돕습니다."**
