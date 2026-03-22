"""
Playwright Player 테스트
Phase 0: 기본 재생 기능 검증

async with async_playwright() 패턴으로 직접 브라우저를 제어합니다.
"""
import pytest
from playwright.async_api import async_playwright
from app.engines.player import PlaywrightPlayer
from app.models.schemas import ActionCreate


@pytest.fixture
async def player():
    """PlaywrightPlayer fixture: 브라우저를 시작하고 테스트 후 종료"""
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        context = await browser.new_context(viewport={"width": 1280, "height": 720})
        page = await context.new_page()

        pl = PlaywrightPlayer()
        # playwright/browser/context/page를 직접 주입 (start_browser() 우회)
        pl.playwright = pw
        pl.browser = browser
        pl.context = context
        pl.page = page
        pl._step_screenshots = []
        pl._video_path = None

        yield pl

        await browser.close()


@pytest.mark.asyncio
async def test_browser_lifecycle():
    """브라우저 시작/종료 테스트"""
    async with async_playwright() as pw:
        player = PlaywrightPlayer()
        player.playwright = pw
        player.browser = await pw.chromium.launch(headless=True)
        player.context = await player.browser.new_context()
        player.page = await player.context.new_page()
        player._step_screenshots = []
        player._video_path = None

        assert player.browser is not None
        assert player.page is not None

        await player.browser.close()
        player.browser = None
        player.page = None

        assert player.browser is None
        assert player.page is None


@pytest.mark.asyncio
async def test_play_simple_scenario(player):
    """간단한 시나리오 재생 테스트"""
    actions = [
        ActionCreate(type="navigate", url="https://example.com"),
        ActionCreate(type="wait", timeout=500),
    ]
    result = await player.play(actions, scenario_id=1)

    assert result.status == "success"
    assert result.steps_passed == 2
    assert result.steps_failed == 0
    assert result.error_message is None
    assert result.duration_ms > 0


@pytest.mark.asyncio
async def test_play_with_failure(player):
    """실패하는 시나리오 테스트 (Fail-Fast 전략 검증)"""
    actions = [
        ActionCreate(type="navigate", url="https://example.com"),
        ActionCreate(type="click", selector="#nonexistent-element"),
    ]
    result = await player.play(actions, scenario_id=2)

    assert result.status == "failed"
    assert result.steps_passed == 1
    assert result.steps_failed == 1
    assert result.error_message is not None
    assert "Step 2" in result.error_message and "failed" in result.error_message


@pytest.mark.asyncio
async def test_play_empty_actions(player):
    """빈 액션 리스트 재생 테스트"""
    result = await player.play([], scenario_id=3)

    assert result.status == "success"
    assert result.steps_passed == 0
    assert result.steps_failed == 0


@pytest.mark.asyncio
async def test_callbacks(player):
    """콜백 함수 테스트"""
    data = {"started": [], "completed": [], "errors": []}

    async def on_start(step, action):
        data["started"].append(step)

    async def on_complete(step, action):
        data["completed"].append(step)

    async def on_error(step, action, error):
        data["errors"].append(step)

    player.on_step_start = on_start
    player.on_step_complete = on_complete
    player.on_step_error = on_error

    await player.play(
        [ActionCreate(type="navigate", url="https://example.com")],
        scenario_id=4,
    )

    assert len(data["started"]) == 1
    assert len(data["completed"]) == 1
    assert len(data["errors"]) == 0
