# [기획서] 차세대 웹 QA 자동화 플랫폼: VeriFlow (베리플로우)

## 1. 프로젝트 개요

### 1.1 프로젝트명

**VeriFlow (베리플로우)**: "Verification(검증)의 흐름(Flow)을 끊김 없이 연결하다."

### 1.2 배경 및 목적

**문제점**:
- 빈번한 UI 변경으로 인한 높은 테스트 유지보수 비용 (평균 주 5시간 이상 소요)
- 신규 기능(101번) 추가 시 기존 기능(99번)에서 발생하는 사이드 이펙트 감지의 어려움
- 셀렉터 깨짐으로 인한 잦은 테스트 실패와 신뢰도 저하

**목적**:
- **UI 변경 대응 시간 80% 단축**: Assisted Self-Healing을 통한 빠른 요소 재탐색
- **안정적인 회귀 테스트 환경**: 비즈니스 로직 중심의 검증으로 사이드 이펙트 조기 발견
- **QA 팀 생산성 향상**: No-Code 인터페이스로 코딩 지식 없이도 자동화 시나리오 작성 가능

### 1.3 핵심 가치 (Core Values)

#### 1. **Intelligent Assisted Healing** (지능형 반자동 복구)
- **기존 문제**: UI 변경 시 셀렉터가 깨져서 테스트가 실패하고, 수동으로 찾아서 수정해야 함
- **VeriFlow 접근**: UI 신분증 기반 유사도 분석으로 변경된 요소의 후보군을 자동 탐색하고, 사용자 확인 후 학습
- **목표**: 유지보수 시간 평균 80% 단축 (주 5시간 → 주 1시간)

#### 2. **Logic-First Validation** (비즈니스 로직 중심 검증)
- **기존 문제**: UI 요소의 존재만 확인하여 실제 계산 로직 오류는 놓치는 경우 발생
- **VeriFlow 접근**: 입력값과 결과값 사이의 연산 규칙을 정의하여 데이터 흐름 무결성 검증
- **적용 범위**: Phase 1에서는 단순 사칙연산, Phase 2부터 복잡한 비즈니스 규칙 지원

#### 3. **No-Code Accessibility** (코드 없는 접근성)
- 시각적 레코딩 인터페이스로 QA 엔지니어가 직접 테스트 시나리오 작성
- 코드형 확장 옵션 제공 (JavaScript/Python expression 삽입 가능)

#### 4. **Web-First, Multi-Platform Ready** (웹 우선, 확장 가능)
- **Phase 0-1**: 웹 전용으로 핵심 가치 검증 (Playwright 기반)
- **Phase 2 이후**: 검증된 기능을 Mobile/Desktop으로 확장

#### 5. **Local-First Privacy & Security** (로컬 우선 보안)
- 모든 연산과 영상 녹화가 로컬 에이전트 내에서 처리
- 보안 폐쇄망 환경에서도 완벽 동작 (금융권, 공공기관)

---

## 2. 시스템 아키텍처

### 2.1 Hub-and-Spoke & Edge Computing

#### Control Center (Master Hub):
- **Orchestrator**: 다중 에이전트의 작업 스케줄링 및 상태 모니터링
- **Workspace Manager**: 여러 웹 서비스별 프로젝트 단위 격리 및 관리
- **Scenario Designer**: No-code 기반 시나리오 편집 및 데이터 매핑 도구
- **Centralized Data Store**: 테스트 결과, 메타데이터, 팀 공용 UI 라이브러리 관리

#### Smart Agent (Edge Spoke):
- **Edge Processing**: 이미지 매칭, 블랙박스 녹화 등 로컬 처리로 네트워크 부하 최소화
- **Execution Engine**: Playwright 기반 웹 자동화 (Phase 2부터 Appium, WinAppDriver 추가)
- **통신 프로토콜**: WebSocket (화면 미러링) + REST API (제어 명령)

### 2.2 검증 엔진 아키텍처 (단계별 구현)

#### **Phase 0-1: 핵심 레이어**
- **Layer 0: Smart Wait**: DOM 안정성 모니터링 및 최적 타이밍 자동 결정
- **Layer 1: Object Insight**: DOM Tree, Shadow DOM, XPath/CSS 기반 요소 탐색
- **Layer 2: Basic Assertions**: 요소 존재, 텍스트, 속성 값 검증

#### **Phase 2: 고급 레이어**
- **Layer 3: Visual Perception**: 이미지 특징점 매칭을 통한 시각적 검증
- **Layer 4: Protocol Insight**: 네트워크 호출 가로채기 및 데이터 정합성 검증

#### **Phase 3: 차별화 레이어**
- **Layer 5: OCR Text Extraction**: 이미지 내 텍스트 추출 및 검증 (선택적 기능)

### 2.3 데이터 지속성 및 스토리지

- **Identity Vault**: 각 요소의 'UI 신분증'을 로컬 SQLite에 저장, 중앙 DB와 비동기 동기화
- **Storage Tiering**: 대용량 영상은 로컬 보관 후 실패 확정 시에만 중앙 전송
- **Secure Encryption**: 민감 데이터는 AES-256 암호화
- **Audit Trail**: 위변조 불가능한 테스트 이력 로그

---

## 3. 핵심 기능 상세 (우선순위별)

### 🔴 Phase 0 (PoC - 2개월)
**목표**: 핵심 가치 검증 및 초기 사용자 피드백

#### 3.1 웹 레코딩 및 재생 엔진
- **기능**: 브라우저 액션 레코딩 (클릭, 입력, 네비게이션) 및 재생
- **기술**: Playwright 기반, Chrome/Edge 지원
- **성공 지표**: 5~10명 실사용자가 기본 시나리오를 작성하고 실행 가능

#### 3.2 기본 Assertion
- 요소 존재 확인 (isVisible, isEnabled)
- 텍스트 검증 (equals, contains)
- 속성 검증 (value, href, class)

#### 3.3 워크스페이스 기본 분리
- 서비스별 프로젝트 격리
- 단순 실행 결과 스크린샷

---

### 🟡 Phase 1 (Web MVP - 4개월)
**목표**: 차별화 기능 구현 및 유지보수 시간 단축 검증

#### 3.4 UI Identity Card (Assisted Self-Healing)

**데이터 구조**:
```json
{
  "element_id": "btn_login_123",
  "selectors": {
    "primary": "#login-button",
    "fallback": ["[data-testid='login']", "button.btn-primary"]
  },
  "context": {
    "parent": "form.login-form",
    "text": "로그인",
    "position": {"x": 450, "y": 320}
  },
  "visual_fingerprint": "hash_abc123",
  "last_updated": "2024-03-19T10:00:00Z"
}
```

**Assisted Healing 로직**:
1. **1차 시도**: 기존 primary selector로 요소 탐색
2. **2차 시도**: fallback selectors 순차 탐색
3. **3차 시도**: UI Identity Card 기반 유사도 분석으로 후보군 추출 (최대 5개)
4. **사용자 확인**:
   - 실시간 실행 시: 팝업으로 즉시 선택 요청
   - CI/CD 실행 시: 다음 실행 전 리뷰 대기열에 추가
5. **학습 및 업데이트**: 사용자 선택 결과를 Identity Card에 반영

**차별점**: 100% 자동이 아닌 "사람 + AI 협업" 방식으로 정확도와 실용성 확보

#### 3.5 비즈니스 로직 검증 (v1)

**Phase 1 지원 범위**: 단순 사칙연산 및 비교 연산
```yaml
# 예시: 할인가 계산 검증
validation:
  type: "calculation"
  inputs:
    - name: "원가"
      selector: "#original-price"
      value_type: "number"
    - name: "할인율"
      selector: "#discount-rate"
      value_type: "number"
  formula: "원가 * (1 - 할인율/100)"
  expected_output:
    selector: "#final-price"
    tolerance: 0.01  # 오차 허용 범위
```

#### 3.6 실시간 컨트롤러
- **Remote Mirroring**: WebSocket 기반 실시간 화면 스트리밍
- **Visual Branching**: 플로우 차트 형태의 조건부 분기 (IF-THEN-ELSE)

#### 3.7 블랙박스 리포트
- **Circular Buffer**: 실패 시점 앞뒤 10초 영상 자동 추출
- **Jira/Slack 연동**: 검토 후 수동 전송

#### 3.8 CI/CD 연동
- CLI 실행 모드 및 exit code 제공
- Webhook을 통한 실시간 결과 통지

---

### 🟢 Phase 2 (고급 기능 - 6개월)
**목표**: 플랫폼 확장 및 엔터프라이즈 기능

#### 3.9 Visual Perception (이미지 매칭)
- 특징점 매칭을 통한 픽셀 단위 검증
- 해상도/테마 변화 대응

#### 3.10 데이터 주입 엔진
- Excel/CSV 파일 매핑
- Faker 라이브러리 기반 랜덤 데이터 생성

#### 3.11 고급 비즈니스 로직 검증
- JavaScript/Python expression 입력 지원
- 복잡한 조건문 및 반복문 처리

#### 3.12 환경 프로파일 관리
- Dev / Staging / Prod 환경별 Base URL 및 계정 정보 관리
- 원클릭 환경 전환

#### 3.13 RBAC 및 대시보드
- 역할 기반 접근 제어
- 전사 성공률 및 ROI 시각화

---

### 🚀 Phase 3 (플랫폼 확장 - 6개월+)
**목표**: Mobile/Desktop 지원 및 AI 기능

#### 3.14 Mobile 지원
- Android/iOS 자동화 (Appium 기반)
- 디바이스 팜 연동

#### 3.15 Desktop 지원
- Windows 애플리케이션 (WinAppDriver)
- macOS 애플리케이션 (선택적)

#### 3.16 AI 기반 기능 (선택적)
- 로컬 LLM 기반 자연어 시나리오 생성
- OCR 텍스트 추출 및 검증

---

## 4. 사용자 시나리오 (Phase 1 기준)

### 시나리오 A: 초기 테스트 작성
1. **워크스페이스 선택**: 'A 쇼핑몰 서비스' 프로젝트 선택
2. **레코딩 시작**: 브라우저 미러링 화면에서 실제 사용자 동작 수행
   - 로그인 → 상품 검색 → 장바구니 추가 → 결제
3. **Assertion 추가**: 각 단계마다 검증 조건 설정
   - "로그인 성공" 텍스트 확인
   - 장바구니 아이템 수량 검증
   - 최종 결제 금액 계산 검증 (원가 * 수량 - 할인)
4. **저장 및 실행**: 시나리오 저장 후 즉시 재생 테스트

### 시나리오 B: UI 변경 대응
1. **개발자 작업**: 101번 기능 추가 시 로그인 버튼 위치 변경 (#login → .btn-auth)
2. **CI/CD 자동 실행**: Git push 시 99번 회귀 테스트 자동 실행
3. **Self-Healing 작동**:
   - 1차: #login 셀렉터 실패
   - 2차: UI Identity Card 분석 → 3개 후보 발견
   - 3차: 리뷰 대기열에 "로그인 버튼 위치 변경 감지" 알림
4. **QA 확인**: 다음 출근 시 리뷰 대기열 확인 → 올바른 요소 선택 → Identity Card 업데이트
5. **재실행**: 업데이트된 셀렉터로 테스트 성공

### 시나리오 C: 사이드 이펙트 발견
1. **101번 기능 배포**: 신규 쿠폰 시스템 추가
2. **회귀 테스트 실행**: 기존 99번 결제 시나리오 자동 실행
3. **로직 검증 실패**:
   - 예상 결제 금액: 10,000원 (상품 10,000원)
   - 실제 결제 금액: 9,000원 (예전 쿠폰이 자동 적용됨)
4. **블랙박스 확인**: 실패 시점 영상에서 "자동 쿠폰 적용" 팝업 발견
5. **Jira 리포트**: 영상 첨부하여 개발팀에 사이드 이펙트 리포트

---

## 5. 기술 스택 (Phase별)

### Phase 0-1: Web MVP

#### Backend
- **언어**: Python 3.11+ (FastAPI)
- **테스트 엔진**: Playwright (Python bindings)
- **데이터베이스**: SQLite (로컬) + PostgreSQL (중앙)
- **통신**: WebSocket (화면 스트리밍) + REST API

#### Frontend (Control Center)
- **프레임워크**: React 18 + TypeScript
- **상태 관리**: Zustand
- **UI 라이브러리**: shadcn/ui (Radix UI)
- **플로우 차트**: ReactFlow

#### Agent (Phase 2부터 단일 실행 파일화 고려)
- Python 단일 실행 파일 (PyInstaller 또는 Nuitka)
- 또는 Electron 기반 크로스 플랫폼 패키징

### Phase 2-3: 확장
- **Mobile**: Appium
- **Desktop**: WinAppDriver (Windows), PyAutoGUI (macOS)
- **OCR**: Tesseract 또는 EasyOCR (선택적)

---

## 6. 개발 로드맵 (수정된 Phase)

### Phase 0: PoC (Proof of Concept) - **2개월**
**목표**: 핵심 가치 검증 및 사용자 피드백 수집

| 주차 | 작업 내용 | 산출물 | 검증 지표 |
|-----|----------|--------|----------|
| 1-2주 | 프로젝트 셋업 및 Playwright 통합 | 기본 프로젝트 구조 | - |
| 3-4주 | 레코딩 엔진 개발 | 클릭/입력 레코딩 기능 | 간단한 시나리오 3개 작성 가능 |
| 5-6주 | 재생 엔진 및 기본 Assertion | 재생 기능 + 기본 검증 | 재생 성공률 90% 이상 |
| 7-8주 | 워크스페이스 기본 관리 | 프로젝트 격리 기능 | 5~10명 파일럿 사용자 테스트 |

**성공 기준**:
- ✅ 5~10명 실사용자가 기본 시나리오 작성/실행 가능
- ✅ 사용자 피드백: "기존 도구 대비 편리하다" 70% 이상
- ✅ **핵심 결정**: Self-Healing 방향성 확정 (100% 자동 vs Assisted)

---

### Phase 1: Web MVP - **4개월**
**목표**: 차별화 기능 구현 및 유지보수 시간 80% 단축 검증

| 기간 | 작업 내용 | 핵심 기능 |
|-----|----------|----------|
| 1개월 | UI Identity Card 엔진 개발 | 요소 지문 생성 및 유사도 분석 |
| 2개월 | Assisted Healing 로직 구현 | 후보 탐색 + 사용자 확인 UI |
| 3개월 | 비즈니스 로직 검증 v1 | 단순 사칙연산 검증 엔진 |
| 4개월 | CI/CD 연동 및 블랙박스 | CLI 모드 + 영상 녹화 |

**성공 기준**:
- ✅ UI 변경 대응 시간 측정: 기존 평균 대비 **80% 단축**
- ✅ 테스트 안정성: 동일 시나리오 10회 실행 시 **성공률 95% 이상**
- ✅ 사용자 채택률: 파일럿 팀의 **50% 이상이 주 1회 이상 사용**

---

### Phase 2: 고급 기능 - **6개월**
**목표**: 엔터프라이즈 기능 및 플랫폼 검증

| 기간 | 작업 내용 |
|-----|----------|
| 1-2개월 | Visual Perception 엔진 |
| 3-4개월 | 데이터 주입 및 고급 검증 |
| 5-6개월 | RBAC, 대시보드, 환경 프로파일 |

---

### Phase 3: 플랫폼 확장 - **6개월+**
**목표**: Mobile/Desktop 지원 (Phase 1-2 성공 시에만 진행)

| 기간 | 작업 내용 | 조건 |
|-----|----------|------|
| 1-3개월 | Android 지원 (Appium) | Phase 1-2 성공률 검증 후 |
| 4-6개월 | iOS 지원 | 고객 요구 확인 후 |
| 7개월+ | Desktop (선택적) | 시장 수요 검증 후 |

---

## 7. 성공 지표 (KPI) - Phase별

### Phase 0: PoC
- **사용자 참여**: 5~10명 파일럿 사용자 확보
- **기능 완성도**: 기본 레코딩/재생 성공률 90%
- **피드백 점수**: "기존 도구 대비 편리하다" 70% 이상

### Phase 1: Web MVP
- **유지보수 시간 단축**: UI 변경 대응 평균 시간 **80% 감소**
  - 기존: 평균 30분/건 → 목표: 평균 6분/건
- **테스트 안정성**: 동일 시나리오 10회 실행 시 **성공률 95% 이상**
- **Self-Healing 정확도**: 사용자 확인 후 최종 선택 **정답률 90% 이상**
- **사용자 채택률**: 파일럿 팀의 **50% 이상이 주 1회 이상 사용**
- **비즈니스 로직 검증**: 사이드 이펙트 조기 발견 사례 **월 3건 이상**

### Phase 2: 고급 기능
- **Visual 검증 정확도**: 이미지 매칭 **오탐률 5% 이하**
- **데이터 주입**: CSV 연동 시나리오 **50개 이상 작성**
- **ROI**: 자동화 공수 절감 시간 **월 100시간 이상**

### Phase 3: 확장
- **플랫폼 커버리지**: Web + Mobile 통합 시나리오 **20개 이상**
- **크로스 플랫폼 일관성**: 동일 로직의 Web/Mobile 검증 결과 **일치율 98% 이상**

---

## 8. 리스크 관리 및 대응 전략

### 기술적 리스크

| 리스크 | 발생 확률 | 영향도 | 대응 전략 |
|--------|----------|--------|----------|
| Self-Healing 정확도 부족 | 높음 | 높음 | **Assisted 방식으로 전환**, 사용자 피드백 기반 점진적 개선 |
| Playwright 호환성 문제 | 중간 | 중간 | 브라우저 버전 고정, 정기 업데이트 테스트 |
| 복잡한 UI 변경 대응 불가 | 높음 | 중간 | **근본적 구조 변경은 수동 수정 안내**, 빠른 수정 도구 제공 |
| 대용량 영상 스토리지 비용 | 중간 | 낮음 | 로컬 보관 + 실패 확정 시에만 전송 |

### 조직적 리스크

| 리스크 | 대응 전략 |
|--------|----------|
| 사용자 채택률 저조 | **Phase 0 파일럿 필수**, 지속적인 사용자 피드백 반영 |
| 개발 일정 지연 | Phase별 최소 기능 집합 명확화, **핵심 기능 우선** |
| 경쟁 제품 출현 | 차별화 포인트 (Assisted Healing, Logic-First) 집중 강화 |

---

## 9. 차별화 요소 (vs 경쟁 제품)

### vs Selenium/Playwright (Native)
- ✅ **Self-Healing**: 셀렉터 깨짐 대응 시간 80% 단축
- ✅ **No-Code**: QA 엔지니어가 코드 없이 시나리오 작성
- ✅ **Logic Validation**: UI 검증을 넘어 비즈니스 로직 검증

### vs Katalon/TestComplete
- ✅ **Assisted Healing**: 100% 자동이 아닌 사람+AI 협업으로 더 정확
- ✅ **Local-First**: 폐쇄망 환경 지원
- ✅ **오픈 확장성**: Phase 2부터 Playwright API 직접 접근 가능

### vs Cypress/Puppeteer
- ✅ **멀티 서비스 관리**: 워크스페이스 격리로 대규모 서비스 관리 용이
- ✅ **CI/CD 최적화**: 변경 감지 리뷰 대기열로 불필요한 중단 최소화

---

## 10. 비즈니스 모델 (예시)

### 오픈소어스 + 엔터프라이즈

#### Free Tier (오픈소스)
- 웹 레코딩/재생 기본 기능
- 로컬 단일 사용자
- 커뮤니티 지원

#### Pro Tier ($49/user/month)
- Assisted Self-Healing
- 비즈니스 로직 검증
- CI/CD 연동
- 이메일 지원

#### Enterprise Tier (Custom Pricing)
- 멀티 서비스 워크스페이스 무제한
- RBAC 및 대시보드
- Mobile/Desktop 지원 (Phase 3)
- 전담 기술 지원 및 온보딩

---

## 11. 다음 단계 (Immediate Action Items)

### 1주차: 기술 검증
- [ ] Playwright Python 기본 레코딩 PoC (2일)
- [ ] WebSocket 화면 스트리밍 PoC (2일)
- [ ] UI Identity Card 데이터 구조 설계 (1일)

### 2-4주차: Phase 0 킥오프
- [ ] 백엔드 API 스켈레톤 (FastAPI)
- [ ] 프론트엔드 기본 레이아웃 (React)
- [ ] 레코딩 엔진 v0.1

### 8주차: 파일럿 사용자 모집
- [ ] 5~10명 파일럿 사용자와 1:1 인터뷰
- [ ] 핵심 질문: "현재 도구의 가장 큰 불편함은?"
- [ ] **성공 기준 재검증**: 실제 유지보수 시간 측정

---

## 12. 결론 및 비전

VeriFlow는 **"100% 자동화의 환상"이 아닌 "80% 시간 절약의 현실"**을 제공합니다.

### 핵심 전략
1. **웹에서 시작**: 가장 성숙한 기술 스택 (Playwright)으로 빠르게 검증
2. **Assisted Healing**: 사람과 AI의 협업으로 정확도와 실용성 확보
3. **점진적 확장**: Phase별 성공 검증 후 플랫폼 확장 결정
4. **측정 가능한 가치**: "유지보수 시간 80% 단축"을 명확한 목표로 설정

### 성공의 조건
- ✅ **Phase 0 필수**: 2개월 내 5~10명 파일럿 사용자 확보 및 피드백
- ✅ **측정 중심**: 매 Phase마다 정량적 KPI 달성 여부 검증
- ✅ **기능 집중**: 모든 플랫폼을 한 번에 하지 않고, 웹에서 차별화 확보

**VeriFlow는 QA 엔지니어의 반복 작업을 줄이고, 더 중요한 전략적 테스트 설계에 집중할 수 있도록 돕습니다.**
