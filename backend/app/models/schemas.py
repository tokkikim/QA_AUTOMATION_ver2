"""
Pydantic Schemas for API Request/Response
Phase 0: 기본 레코딩/재생 스키마
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


# ============================================================================
# Recording & Playback Schemas
# ============================================================================

class ActionBase(BaseModel):
    """브라우저 액션 기본 스키마"""
    type: str = Field(..., description="액션 타입: click, type, navigate, wait")
    selector: Optional[str] = Field(None, description="CSS/XPath 셀렉터")
    value: Optional[str] = Field(None, description="입력값 (type 액션용)")
    url: Optional[str] = Field(None, description="URL (navigate 액션용)")
    timeout: int = Field(5000, description="타임아웃 (ms)")


class ActionCreate(ActionBase):
    """액션 생성 요청"""
    pass


class ActionResponse(ActionBase):
    """액션 응답"""
    id: int
    timestamp: datetime
    screenshot_path: Optional[str] = None

    model_config = {"from_attributes": True}


class ScenarioBase(BaseModel):
    """테스트 시나리오 기본 스키마"""
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    workspace_id: int = Field(..., description="워크스페이스 ID")


class AssertionDefSchema(BaseModel):
    """Assertion 정의 스키마 (ScenarioCreate 앞에 위치해야 함)"""
    type: str = Field(
        ...,
        description="is_visible | has_text | has_value | has_attribute | url_contains | calculation"
    )
    selector: Optional[str] = None
    expected: Optional[Any] = None
    attribute: Optional[str] = None
    formula: Optional[str] = None
    tolerance: float = Field(0.01, ge=0.0)
    description: str = ""


class ScenarioCreate(ScenarioBase):
    """시나리오 생성 요청"""
    actions: List[ActionCreate] = Field(default_factory=list)
    assertions: List[AssertionDefSchema] = Field(default_factory=list)


class ScenarioUpdate(BaseModel):
    """시나리오 수정 요청"""
    name: Optional[str] = None
    description: Optional[str] = None
    actions: Optional[List[ActionCreate]] = None


class ScenarioResponse(ScenarioBase):
    """시나리오 응답"""
    id: int
    created_at: datetime
    updated_at: datetime
    actions: List[ActionResponse] = []

    model_config = {"from_attributes": True}


# ============================================================================
# Execution Schemas
# ============================================================================

class ExecutionStatus(BaseModel):
    """실행 상태"""
    status: str = Field(..., description="pending, running, success, failed")
    current_step: int = Field(0, description="현재 실행 중인 스텝")
    total_steps: int = Field(0, description="전체 스텝 수")
    message: Optional[str] = None


class ExecutionResult(BaseModel):
    """실행 결과"""
    scenario_id: int
    status: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    duration_ms: Optional[int] = None
    steps_passed: int = 0
    steps_failed: int = 0
    error_message: Optional[str] = None
    screenshots: List[str] = Field(default_factory=list)
    video_path: Optional[str] = None


# ============================================================================
# Workspace Schemas
# ============================================================================

class WorkspaceBase(BaseModel):
    """워크스페이스 기본 스키마"""
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    base_url: str = Field(..., description="테스트 대상 URL")


class WorkspaceCreate(WorkspaceBase):
    """워크스페이스 생성 요청"""
    pass


class WorkspaceUpdate(BaseModel):
    """워크스페이스 수정 요청"""
    name: Optional[str] = None
    description: Optional[str] = None
    base_url: Optional[str] = None


class WorkspaceResponse(WorkspaceBase):
    """워크스페이스 응답"""
    id: int
    created_at: datetime
    updated_at: datetime
    scenario_count: int = 0

    model_config = {"from_attributes": True}


# ============================================================================
# UI Identity Card Schemas (Phase 1용 - 미리 정의)
# ============================================================================

class ElementSelector(BaseModel):
    """요소 셀렉터 정보"""
    primary: str = Field(..., description="기본 셀렉터")
    fallback: List[str] = Field(default_factory=list, description="대체 셀렉터")


class ElementContext(BaseModel):
    """요소 컨텍스트 정보"""
    parent: Optional[str] = None
    text: Optional[str] = None
    position: Optional[Dict[str, float]] = None


class UIIdentityCard(BaseModel):
    """UI 신분증 (Phase 1)"""
    element_id: str
    selectors: ElementSelector
    context: ElementContext
    visual_fingerprint: Optional[str] = None
    last_updated: datetime
    confidence_score: float = Field(1.0, ge=0.0, le=1.0)


# ============================================================================
# Assertion Schemas
# ============================================================================

class AssertionResultSchema(BaseModel):
    """Assertion 실행 결과 스키마"""
    passed: bool
    assertion_type: str
    selector: Optional[str] = None
    expected: Optional[Any] = None
    actual: Optional[Any] = None
    description: str = ""
    error_message: Optional[str] = None


class ScenarioRunResult(BaseModel):
    """시나리오 실행 결과 (액션 + Assertion 포함)"""
    scenario_id: int
    status: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    duration_ms: Optional[int] = None
    steps_passed: int = 0
    steps_failed: int = 0
    assertions_passed: int = 0
    assertions_failed: int = 0
    error_message: Optional[str] = None
    assertion_results: List[AssertionResultSchema] = Field(default_factory=list)
    screenshots: List[str] = Field(default_factory=list)


# ============================================================================
# WebSocket Schemas
# ============================================================================

class WSMessage(BaseModel):
    """WebSocket 메시지"""
    type: str = Field(..., description="message, status, error, screenshot")
    data: Dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=datetime.now)


class WSScreenshot(BaseModel):
    """WebSocket 스크린샷 메시지"""
    image_base64: str
    width: int
    height: int
    timestamp: datetime = Field(default_factory=datetime.now)


# ============================================================================
# Common Response Schemas
# ============================================================================

class SuccessResponse(BaseModel):
    """성공 응답"""
    success: bool = True
    message: str
    data: Optional[Dict[str, Any]] = None


class ErrorResponse(BaseModel):
    """에러 응답"""
    success: bool = False
    error_code: str
    message: str
    details: Optional[Dict[str, Any]] = None
