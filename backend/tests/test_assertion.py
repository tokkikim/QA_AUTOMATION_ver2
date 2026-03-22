"""
Assertion Engine 테스트
Phase 0: 4가지 Assertion 타입 검증
실제 Playwright 브라우저 사용 (example.com 기반)
"""
import pytest
from playwright.async_api import async_playwright
from app.engines.assertion import AssertionEngine, AssertionDef


@pytest.fixture
async def page():
    """테스트용 Playwright 페이지"""
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        context = await browser.new_context()
        p = await context.new_page()
        await p.goto("https://example.com", wait_until="networkidle")
        yield p
        await browser.close()


@pytest.fixture
def engine(page):
    return AssertionEngine(page)


# ============================================================================
# is_visible
# ============================================================================

@pytest.mark.asyncio
async def test_is_visible_pass(engine):
    """존재하는 요소 가시성 확인"""
    result = await engine.run(AssertionDef(
        type="is_visible",
        selector="h1",
        expected=True,
    ))
    assert result.passed is True
    assert result.assertion_type == "is_visible"


@pytest.mark.asyncio
async def test_is_visible_not_found(engine):
    """존재하지 않는 요소"""
    result = await engine.run(AssertionDef(
        type="is_visible",
        selector="#nonexistent-element-xyz",
        expected=True,
    ))
    assert result.passed is False
    assert result.error_message is not None


# ============================================================================
# has_text
# ============================================================================

@pytest.mark.asyncio
async def test_has_text_contains_pass(engine):
    """텍스트 포함 검증 (기본)"""
    result = await engine.run(AssertionDef(
        type="has_text",
        selector="h1",
        expected="Example Domain",
    ))
    assert result.passed is True


@pytest.mark.asyncio
async def test_has_text_equals_pass(engine):
    """텍스트 완전 일치 검증"""
    result = await engine.run(AssertionDef(
        type="has_text",
        selector="h1",
        expected="equals:Example Domain",
    ))
    assert result.passed is True


@pytest.mark.asyncio
async def test_has_text_fail(engine):
    """텍스트 불일치"""
    result = await engine.run(AssertionDef(
        type="has_text",
        selector="h1",
        expected="This text does not exist",
    ))
    assert result.passed is False
    assert result.error_message is not None


@pytest.mark.asyncio
async def test_has_text_element_not_found(engine):
    """요소 없을 때"""
    result = await engine.run(AssertionDef(
        type="has_text",
        selector="#ghost",
        expected="text",
    ))
    assert result.passed is False


# ============================================================================
# has_attribute
# ============================================================================

@pytest.mark.asyncio
async def test_has_attribute_pass(engine):
    """링크 href 속성 존재 확인 (값은 사이트마다 다를 수 있으므로 존재 여부만 검증)"""
    result = await engine.run(AssertionDef(
        type="has_attribute",
        selector="a",
        attribute="href",
        expected=None,   # 값 상관없이 존재 여부만 확인
    ))
    assert result.passed is True


@pytest.mark.asyncio
async def test_has_attribute_fail(engine):
    """잘못된 속성값"""
    result = await engine.run(AssertionDef(
        type="has_attribute",
        selector="a",
        attribute="href",
        expected="https://wrong-url.com",
    ))
    assert result.passed is False


@pytest.mark.asyncio
async def test_has_attribute_existence_check(engine):
    """속성 존재 여부만 확인 (expected=None)"""
    result = await engine.run(AssertionDef(
        type="has_attribute",
        selector="a",
        attribute="href",
        expected=None,
    ))
    assert result.passed is True


# ============================================================================
# url_contains
# ============================================================================

@pytest.mark.asyncio
async def test_url_contains_pass(engine):
    """URL 포함 검증"""
    result = await engine.run(AssertionDef(
        type="url_contains",
        expected="example.com",
    ))
    assert result.passed is True


@pytest.mark.asyncio
async def test_url_contains_fail(engine):
    """잘못된 URL"""
    result = await engine.run(AssertionDef(
        type="url_contains",
        expected="google.com",
    ))
    assert result.passed is False


# ============================================================================
# calculation (HTML 파일 기반)
# ============================================================================

@pytest.fixture
async def calc_page():
    """계산 검증용 인라인 HTML 페이지"""
    html = """
    <html>
    <body>
        <input id="price" value="10000">
        <input id="discount" value="20">
        <span id="result">8000</span>
    </body>
    </html>
    """
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        context = await browser.new_context()
        p = await context.new_page()
        await p.set_content(html)
        yield p
        await browser.close()


@pytest.fixture
def calc_engine(calc_page):
    return AssertionEngine(calc_page)


@pytest.mark.asyncio
async def test_calculation_pass(calc_engine):
    """할인가 계산 검증 (10000 * (1 - 20/100) = 8000)"""
    result = await calc_engine.run(AssertionDef(
        type="calculation",
        expected={
            "inputs": {
                "price": "#price",
                "discount": "#discount",
            },
            "formula": "price * (1 - discount / 100)",
            "output_selector": "#result",
        },
        tolerance=0.01,
        description="할인가 검증",
    ))
    assert result.passed is True, result.error_message


@pytest.mark.asyncio
async def test_calculation_fail(calc_engine):
    """잘못된 결과값 검증"""
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        context = await browser.new_context()
        p = await context.new_page()
        await p.set_content("""
        <html><body>
            <input id="price" value="10000">
            <input id="discount" value="20">
            <span id="result">9999</span>
        </body></html>
        """)
        engine = AssertionEngine(p)
        result = await engine.run(AssertionDef(
            type="calculation",
            expected={
                "inputs": {"price": "#price", "discount": "#discount"},
                "formula": "price * (1 - discount / 100)",
                "output_selector": "#result",
            },
            tolerance=0.01,
        ))
        assert result.passed is False
        assert result.error_message is not None
        await browser.close()


# ============================================================================
# unknown type
# ============================================================================

@pytest.mark.asyncio
async def test_unknown_assertion_type(engine):
    """알 수 없는 Assertion 타입"""
    result = await engine.run(AssertionDef(
        type="not_a_real_type",
        selector="h1",
    ))
    assert result.passed is False
    assert "Unknown assertion type" in result.error_message
