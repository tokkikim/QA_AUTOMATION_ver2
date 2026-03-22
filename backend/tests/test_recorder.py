"""
Playwright Recorder 테스트
Phase 0: 기본 레코딩 기능 검증
"""
import pytest
from app.engines.recorder import PlaywrightRecorder
from app.models.schemas import ActionCreate


@pytest.fixture
async def recorder():
    """Recorder fixture"""
    rec = PlaywrightRecorder()
    await rec.start_browser(headless=True)
    yield rec
    await rec.stop_browser()


@pytest.mark.asyncio
async def test_browser_lifecycle():
    """브라우저 시작/종료 테스트"""
    recorder = PlaywrightRecorder()

    # 시작
    await recorder.start_browser(headless=True)
    assert recorder.browser is not None
    assert recorder.page is not None

    # 종료
    await recorder.stop_browser()
    assert recorder.browser is None
    assert recorder.page is None


@pytest.mark.asyncio
async def test_navigate(recorder):
    """네비게이션 테스트"""
    action = await recorder.navigate("https://example.com")

    assert action.type == "navigate"
    assert action.url == "https://example.com"
    assert recorder.page.url == "https://example.com/"


@pytest.mark.asyncio
async def test_recording_lifecycle(recorder):
    """레코딩 시작/중지 테스트"""
    # 레코딩 시작
    await recorder.start_recording()
    assert recorder.is_recording is True
    assert len(recorder.actions) == 0

    # 액션 수행
    await recorder.navigate("https://example.com")
    await recorder.wait(100)

    # 레코딩 중지
    actions = recorder.stop_recording()
    assert recorder.is_recording is False
    assert len(actions) == 2
    assert actions[0].type == "navigate"
    assert actions[1].type == "wait"


@pytest.mark.asyncio
async def test_get_page_info(recorder):
    """페이지 정보 조회 테스트"""
    await recorder.navigate("https://example.com")
    info = await recorder.get_page_info()

    assert "url" in info
    assert "title" in info
    assert "viewport" in info
    assert info["url"] == "https://example.com/"


@pytest.mark.asyncio
async def test_screenshot_capture(recorder):
    """스크린샷 캡처 테스트"""
    await recorder.navigate("https://example.com")
    screenshot_b64 = await recorder.get_screenshot_base64()

    assert screenshot_b64 is not None
    assert len(screenshot_b64) > 0
    # Base64 문자열 검증
    assert isinstance(screenshot_b64, str)
