"""
시나리오 E2E 통합 테스트 (3개 실제 시나리오)
Phase 0: 기획서 사용자 시나리오 A/B/C 검증

시나리오 A: 기본 접속 + 텍스트 검증
시나리오 B: 링크 클릭 + URL 변화 검증
시나리오 C: 잘못된 Assertion 실패 감지 (사이드 이펙트 발견 시뮬레이션)

주의: Playwright를 직접 실행합니다 (httpx ASGI transport 내에서는 subprocess 충돌).
"""
import pytest
from playwright.async_api import async_playwright
from app.engines.player import PlaywrightPlayer
from app.engines.assertion import AssertionEngine, AssertionDef
from app.models.schemas import ActionCreate, AssertionDefSchema


@pytest.fixture
async def browser():
    """공유 Playwright 브라우저 (시나리오별로 새 page 생성)"""
    async with async_playwright() as pw:
        b = await pw.chromium.launch(headless=True)
        yield b
        await b.close()


async def _run_scenario(browser, actions: list, assertions: list) -> dict:
    """시나리오 실행 헬퍼: 액션 재생 + Assertion 실행"""
    context = await browser.new_context(viewport={"width": 1280, "height": 720})
    page = await context.new_page()

    player = PlaywrightPlayer()
    # inject browser/page directly
    player.browser = browser
    player.context = context
    player.page = page
    player._step_screenshots = []
    player._video_path = None
    player._playwright_injected = True

    action_objs = [
        ActionCreate(**{k: v for k, v in a.items() if k in ActionCreate.model_fields})
        for a in actions
    ]
    play_result = await player.play(action_objs, scenario_id=0)

    # Assertion 실행
    assertion_results = []
    assertions_passed = 0
    assertions_failed = 0
    if play_result.status == "success" and assertions and page:
        engine = AssertionEngine(page)
        for a_def in assertions:
            ad = AssertionDef(**{k: v for k, v in a_def.items() if k in AssertionDef.__dataclass_fields__})
            ar = await engine.run(ad)
            assertion_results.append({
                "passed": ar.passed,
                "assertion_type": ar.assertion_type,
                "description": ar.description,
                "expected": str(ar.expected),
                "actual": str(ar.actual),
                "error_message": ar.error_message,
            })
            if ar.passed:
                assertions_passed += 1
            else:
                assertions_failed += 1

    await context.close()

    overall_status = play_result.status
    if overall_status == "success" and assertions_failed > 0:
        overall_status = "failed"

    return {
        "status": overall_status,
        "steps_passed": play_result.steps_passed,
        "steps_failed": play_result.steps_failed,
        "assertions_passed": assertions_passed,
        "assertions_failed": assertions_failed,
        "assertion_results": assertion_results,
    }


# ============================================================================
# 시나리오 A: 기본 접속 + 페이지 텍스트 검증
# ============================================================================

@pytest.mark.asyncio
async def test_scenario_a_basic_navigation_with_assertion(browser):
    """
    시나리오 A: example.com 접속 후 'Example Domain' 텍스트 확인

    액션: navigate → example.com
    Assertion: h1 텍스트가 'Example Domain' 포함하는지
    """
    result = await _run_scenario(
        browser,
        actions=[
            {"type": "navigate", "url": "https://example.com"},
        ],
        assertions=[
            {"type": "is_visible", "selector": "h1", "expected": True, "description": "제목 요소 가시성 확인"},
            {"type": "has_text", "selector": "h1", "expected": "Example Domain", "description": "제목 텍스트 확인"},
            {"type": "url_contains", "expected": "example.com", "description": "URL 확인"},
        ],
    )

    assert result["status"] == "success"
    assert result["steps_passed"] == 1
    assert result["steps_failed"] == 0
    assert result["assertions_passed"] == 3
    assert result["assertions_failed"] == 0

    for ar in result["assertion_results"]:
        assert ar["passed"] is True, f"Assertion failed: {ar['description']} - {ar['error_message']}"


# ============================================================================
# 시나리오 B: 링크 클릭 + URL 변화 검증
# ============================================================================

@pytest.mark.asyncio
async def test_scenario_b_link_click_url_assertion(browser):
    """
    시나리오 B: example.com 접속 후 'More information' 링크 클릭 → URL 변화 확인
    """
    result = await _run_scenario(
        browser,
        actions=[
            {"type": "navigate", "url": "https://example.com"},
            {"type": "click", "selector": "a"},
        ],
        assertions=[
            {"type": "url_contains", "expected": "iana.org", "description": "링크 클릭 후 IANA 페이지로 이동 확인"},
            {"type": "is_visible", "selector": "h1", "expected": True, "description": "새 페이지 제목 존재 확인"},
        ],
    )

    assert result["status"] == "success"
    assert result["steps_passed"] == 2
    assert result["assertions_passed"] == 2


# ============================================================================
# 시나리오 C: Assertion 실패 감지 (사이드 이펙트 발견 시뮬레이션)
# ============================================================================

@pytest.mark.asyncio
async def test_scenario_c_assertion_failure_detection(browser):
    """
    시나리오 C: 잘못된 텍스트 기대값 → Assertion 실패 감지

    기획서의 핵심 목표: 사이드 이펙트를 Assertion으로 조기 발견
    """
    result = await _run_scenario(
        browser,
        actions=[
            {"type": "navigate", "url": "https://example.com"},
        ],
        assertions=[
            {"type": "has_text", "selector": "h1", "expected": "Example Domain",
             "description": "올바른 텍스트 (통과해야 함)"},
            {"type": "has_text", "selector": "h1", "expected": "equals:Wrong Title That Should Fail",
             "description": "잘못된 텍스트 (실패해야 함) - 사이드 이펙트 시뮬레이션"},
        ],
    )

    # 액션은 성공, Assertion 1개 실패 → 전체 failed
    assert result["status"] == "failed"
    assert result["steps_passed"] == 1
    assert result["steps_failed"] == 0
    assert result["assertions_passed"] == 1
    assert result["assertions_failed"] == 1

    # 실패한 Assertion 상세 정보 확인
    failed = [r for r in result["assertion_results"] if not r["passed"]]
    assert len(failed) == 1
    assert "Wrong Title" in failed[0]["expected"]
    assert failed[0]["error_message"] is not None
