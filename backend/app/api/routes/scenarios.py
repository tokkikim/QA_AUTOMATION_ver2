"""
Scenario Routes
Phase 0 (고도화): 시나리오 CRUD + Assertion 포함 실행 API
"""
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, HTTPException
from playwright.async_api import async_playwright
from app.models.schemas import (
    ScenarioCreate,
    ScenarioUpdate,
    ScenarioResponse,
    ActionResponse,
    ScenarioRunResult,
    AssertionResultSchema,
    SuccessResponse,
)
from app.engines.player import PlaywrightPlayer
from app.engines.assertion import AssertionEngine, AssertionDef

router = APIRouter()

# Phase 0: 인메모리 저장소
_scenarios: dict = {}
_next_id = 1


@router.post("", response_model=ScenarioResponse, status_code=201)
async def create_scenario(payload: ScenarioCreate):
    """시나리오 생성 (액션 + Assertion 포함)"""
    global _next_id

    now = datetime.now()
    actions = [
        ActionResponse(id=i + 1, timestamp=now, **action.model_dump())
        for i, action in enumerate(payload.actions)
    ]

    scenario = {
        "id": _next_id,
        "name": payload.name,
        "description": payload.description,
        "workspace_id": payload.workspace_id,
        "created_at": now,
        "updated_at": now,
        "actions": actions,
        "assertions": [a.model_dump() for a in payload.assertions],
    }

    _scenarios[_next_id] = scenario
    _next_id += 1

    return ScenarioResponse(**scenario)


@router.get("", response_model=List[ScenarioResponse])
async def list_scenarios(workspace_id: Optional[int] = None):
    """시나리오 목록 조회"""
    scenarios = list(_scenarios.values())
    if workspace_id is not None:
        scenarios = [s for s in scenarios if s["workspace_id"] == workspace_id]
    return [ScenarioResponse(**s) for s in scenarios]


@router.get("/{scenario_id}", response_model=ScenarioResponse)
async def get_scenario(scenario_id: int):
    """시나리오 단건 조회"""
    if scenario_id not in _scenarios:
        raise HTTPException(status_code=404, detail="Scenario not found")
    return ScenarioResponse(**_scenarios[scenario_id])


@router.put("/{scenario_id}", response_model=ScenarioResponse)
async def update_scenario(scenario_id: int, payload: ScenarioUpdate):
    """시나리오 수정"""
    if scenario_id not in _scenarios:
        raise HTTPException(status_code=404, detail="Scenario not found")

    s = _scenarios[scenario_id]
    now = datetime.now()

    if payload.name is not None:
        s["name"] = payload.name
    if payload.description is not None:
        s["description"] = payload.description
    if payload.actions is not None:
        s["actions"] = [
            ActionResponse(id=i + 1, timestamp=now, **a.model_dump())
            for i, a in enumerate(payload.actions)
        ]

    s["updated_at"] = now
    return ScenarioResponse(**s)


@router.delete("/{scenario_id}", response_model=SuccessResponse)
async def delete_scenario(scenario_id: int):
    """시나리오 삭제"""
    if scenario_id not in _scenarios:
        raise HTTPException(status_code=404, detail="Scenario not found")
    del _scenarios[scenario_id]
    return SuccessResponse(message=f"Scenario {scenario_id} deleted")


@router.post("/{scenario_id}/run", response_model=ScenarioRunResult)
async def run_scenario(scenario_id: int):
    """
    시나리오 실행 (액션 재생 + Assertion 검증)

    실행 흐름:
    1. 저장된 액션 시퀀스를 Playwright로 재생
    2. 재생 완료 후 Assertion 순차 실행
    3. 통합 결과 반환
    """
    if scenario_id not in _scenarios:
        raise HTTPException(status_code=404, detail="Scenario not found")

    scenario = _scenarios[scenario_id]
    actions = scenario.get("actions", [])
    assertion_defs_raw = scenario.get("assertions", [])

    if not actions:
        raise HTTPException(status_code=400, detail="Scenario has no actions")

    started_at = datetime.now()

    try:
        async with async_playwright() as pw:
            player = PlaywrightPlayer()
            await player.start_browser(headless=True, playwright=pw)

            # 1단계: 액션 재생
            play_result = await player.play(actions, scenario_id=scenario_id)

            # 2단계: Assertion 실행 (액션이 성공한 경우에만)
            assertion_results: List[AssertionResultSchema] = []
            if play_result.status == "success" and assertion_defs_raw and player.page:
                engine = AssertionEngine(player.page)
                assertion_defs = [AssertionDef(**d) for d in assertion_defs_raw]
                raw_results = await engine.run_all(assertion_defs)

                assertion_results = [
                    AssertionResultSchema(
                        passed=r.passed,
                        assertion_type=r.assertion_type,
                        selector=r.selector,
                        expected=r.expected,
                        actual=r.actual,
                        description=r.description,
                        error_message=r.error_message,
                    )
                    for r in raw_results
                ]

            await player.stop_browser()

            completed_at = datetime.now()
            assertions_passed = sum(1 for r in assertion_results if r.passed)
            assertions_failed = sum(1 for r in assertion_results if not r.passed)

            # 전체 상태: 액션 실패 OR Assertion 실패 시 failed
            overall_status = play_result.status
            if overall_status == "success" and assertions_failed > 0:
                overall_status = "failed"

            return ScenarioRunResult(
                scenario_id=scenario_id,
                status=overall_status,
                started_at=started_at,
                completed_at=completed_at,
                duration_ms=int((completed_at - started_at).total_seconds() * 1000),
                steps_passed=play_result.steps_passed,
                steps_failed=play_result.steps_failed,
                assertions_passed=assertions_passed,
                assertions_failed=assertions_failed,
                error_message=play_result.error_message,
                assertion_results=assertion_results,
            )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Execution failed: {str(e)}")
