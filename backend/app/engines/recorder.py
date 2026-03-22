"""
Playwright Recording Engine
Phase 0 (고도화): 자동 이벤트 캡처 + Assertion 자동 제안
"""
import asyncio
import base64
import json
from datetime import datetime
from typing import List, Optional, Dict, Any, Callable
from pathlib import Path

from playwright.async_api import async_playwright, Browser, Page, BrowserContext
from app.core.config import settings
from app.models.schemas import ActionCreate


# JS: 페이지에 주입하여 사용자 이벤트를 캡처하는 스크립트
_CAPTURE_SCRIPT = """
(() => {
    if (window.__veriflow_injected) return;
    window.__veriflow_injected = true;
    window.__veriflow_events = [];

    function getSelector(el) {
        if (!el) return '';
        if (el.id) return '#' + el.id;
        if (el.dataset && el.dataset.testid) return '[data-testid="' + el.dataset.testid + '"]';
        // aria-label
        if (el.getAttribute('aria-label')) {
            return el.tagName.toLowerCase() + '[aria-label="' + el.getAttribute('aria-label') + '"]';
        }
        // 텍스트 기반 (버튼, 링크)
        const text = el.textContent.trim().slice(0, 30);
        if (text && (el.tagName === 'BUTTON' || el.tagName === 'A')) {
            return el.tagName.toLowerCase() + ':has-text("' + text + '")';
        }
        // class 기반
        if (el.className && typeof el.className === 'string') {
            const cls = el.className.trim().split(/\\s+/)[0];
            if (cls) return el.tagName.toLowerCase() + '.' + cls;
        }
        return el.tagName.toLowerCase();
    }

    // 클릭 이벤트
    document.addEventListener('click', function(e) {
        const el = e.target;
        if (!el) return;
        window.__veriflow_events.push({
            type: 'click',
            selector: getSelector(el),
            tag: el.tagName,
            text: el.textContent.trim().slice(0, 50),
            timestamp: Date.now()
        });
    }, true);

    // 입력 이벤트 (debounce: 마지막 입력만 저장)
    let inputTimer = null;
    document.addEventListener('input', function(e) {
        const el = e.target;
        if (!el || !el.value) return;
        clearTimeout(inputTimer);
        inputTimer = setTimeout(() => {
            window.__veriflow_events.push({
                type: 'type',
                selector: getSelector(el),
                value: el.value,
                tag: el.tagName,
                timestamp: Date.now()
            });
        }, 500);
    }, true);

    // select 변경
    document.addEventListener('change', function(e) {
        const el = e.target;
        if (!el || el.tagName !== 'SELECT') return;
        window.__veriflow_events.push({
            type: 'select',
            selector: getSelector(el),
            value: el.value,
            timestamp: Date.now()
        });
    }, true);
})();
"""

# JS: 이벤트 버퍼를 읽고 비우는 스크립트
_FLUSH_SCRIPT = """
(() => {
    const events = window.__veriflow_events || [];
    window.__veriflow_events = [];
    return JSON.stringify(events);
})()
"""


class AssertionSuggestion:
    """Assertion 자동 제안 결과"""
    def __init__(self, assertion_type: str, selector: str, expected: Any, description: str):
        self.assertion_type = assertion_type
        self.selector = selector
        self.expected = expected
        self.description = description

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.assertion_type,
            "selector": self.selector,
            "expected": self.expected,
            "description": self.description,
        }


class PlaywrightRecorder:
    """
    Playwright 기반 웹 액션 레코더 (고도화)

    기능:
    - 브라우저 시작/종료
    - 수동 액션 기록 (navigate, click, type, wait)
    - 자동 이벤트 캡처 (JS injection으로 사용자 동작 감지)
    - Assertion 자동 제안 (액션 전후 DOM 변화 분석)
    - 스크린샷 자동 캡처
    """

    def __init__(self):
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.actions: List[ActionCreate] = []
        self.is_recording = False
        self._auto_capture_task: Optional[asyncio.Task] = None

        # 이벤트 콜백 (외부에서 실시간 액션 수신)
        self.on_action_captured: Optional[Callable] = None

        self.screenshots_dir = Path(settings.SCREENSHOTS_DIR)
        self.screenshots_dir.mkdir(parents=True, exist_ok=True)

    # -------------------------------------------------------------------------
    # 브라우저 라이프사이클
    # -------------------------------------------------------------------------

    async def start_browser(self, headless: bool = False) -> None:
        """브라우저 시작"""
        if self.browser:
            raise RuntimeError("Browser is already running")

        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            headless=headless,
            args=["--start-maximized"],
        )
        self.context = await self.browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent="VeriFlow-Recorder/0.1.0",
        )
        self.page = await self.context.new_page()
        self.page.set_default_timeout(settings.PLAYWRIGHT_TIMEOUT)

        # 페이지 이동 시 JS 자동 재주입
        self.page.on("framenavigated", self._on_frame_navigated)

        print(f"✅ Browser started (headless={headless})")

    async def stop_browser(self) -> None:
        """브라우저 종료"""
        await self._stop_auto_capture()

        for attr in ("page", "context", "browser", "playwright"):
            obj = getattr(self, attr)
            if obj:
                await obj.close() if hasattr(obj, "close") and asyncio.iscoroutinefunction(obj.close) else None
                if attr == "playwright" and obj:
                    await obj.stop()
                setattr(self, attr, None)

        print("✅ Browser stopped")

    async def _on_frame_navigated(self, frame) -> None:
        """페이지 이동 시 JS 재주입"""
        if frame == self.page.main_frame:
            try:
                await self.page.evaluate(_CAPTURE_SCRIPT)
            except Exception:
                pass  # 페이지 전환 중 오류 무시

    # -------------------------------------------------------------------------
    # 레코딩 라이프사이클
    # -------------------------------------------------------------------------

    async def start_recording(self, auto_capture: bool = True) -> None:
        """
        레코딩 시작

        Args:
            auto_capture: JS 자동 이벤트 캡처 활성화 여부
        """
        if not self.page:
            raise RuntimeError("Browser not started. Call start_browser() first.")

        self.is_recording = True
        self.actions = []

        # JS 주입
        try:
            await self.page.evaluate(_CAPTURE_SCRIPT)
        except Exception:
            pass

        # 자동 캡처 루프 시작
        if auto_capture:
            self._auto_capture_task = asyncio.create_task(self._auto_capture_loop())

        print("🔴 Recording started" + (" (auto-capture ON)" if auto_capture else ""))

    def stop_recording(self) -> List[ActionCreate]:
        """레코딩 중지 후 액션 리스트 반환"""
        self.is_recording = False
        asyncio.ensure_future(self._stop_auto_capture())
        print(f"⏹️ Recording stopped. Captured {len(self.actions)} actions")
        return self.actions

    async def _stop_auto_capture(self) -> None:
        """자동 캡처 루프 종료"""
        if self._auto_capture_task:
            self._auto_capture_task.cancel()
            try:
                await self._auto_capture_task
            except asyncio.CancelledError:
                pass
            self._auto_capture_task = None

    # -------------------------------------------------------------------------
    # 자동 이벤트 캡처 루프
    # -------------------------------------------------------------------------

    async def _auto_capture_loop(self) -> None:
        """
        JS 이벤트 버퍼를 폴링하여 사용자 동작을 자동 캡처

        200ms 간격으로 페이지에서 이벤트를 수집합니다.
        """
        while self.is_recording:
            await asyncio.sleep(0.2)
            if not self.page or not self.is_recording:
                break
            await self._flush_js_events()

    async def _flush_js_events(self) -> None:
        """JS 버퍼에서 이벤트를 읽어 actions에 추가"""
        try:
            raw = await self.page.evaluate(_FLUSH_SCRIPT)
            events: List[Dict] = json.loads(raw) if raw else []
        except Exception:
            return

        for ev in events:
            action = self._js_event_to_action(ev)
            if action:
                self._append_action(action)

    def _js_event_to_action(self, ev: Dict) -> Optional[ActionCreate]:
        """JS 이벤트 딕셔너리 → ActionCreate 변환"""
        ev_type = ev.get("type")
        selector = ev.get("selector", "").strip()

        if not selector:
            return None

        if ev_type == "click":
            return ActionCreate(type="click", selector=selector)
        elif ev_type == "type":
            return ActionCreate(type="type", selector=selector, value=ev.get("value", ""))
        elif ev_type == "select":
            return ActionCreate(type="select", selector=selector, value=ev.get("value", ""))
        return None

    def _append_action(self, action: ActionCreate) -> None:
        """중복 제거 후 액션 추가"""
        # 연속 동일 액션 제거 (click 중복 방지)
        if self.actions:
            last = self.actions[-1]
            if (last.type == action.type
                    and last.selector == action.selector
                    and last.type == "click"):
                return

        self.actions.append(action)

        if self.on_action_captured:
            asyncio.ensure_future(self.on_action_captured(action))

    # -------------------------------------------------------------------------
    # 수동 액션 메서드
    # -------------------------------------------------------------------------

    async def navigate(self, url: str) -> ActionCreate:
        """페이지 네비게이션"""
        if not self.page:
            raise RuntimeError("Browser not started")

        print(f"🌐 Navigating to: {url}")
        await self.page.goto(url, wait_until="networkidle")

        action = ActionCreate(type="navigate", url=url, timeout=settings.PLAYWRIGHT_TIMEOUT)
        if self.is_recording:
            self.actions.append(action)
        return action

    async def click(self, selector: str) -> ActionCreate:
        """요소 클릭"""
        if not self.page:
            raise RuntimeError("Browser not started")

        print(f"👆 Clicking: {selector}")
        await self.page.wait_for_selector(selector, state="visible")
        await self.page.click(selector)
        await self.page.wait_for_load_state("networkidle")

        action = ActionCreate(type="click", selector=selector, timeout=settings.PLAYWRIGHT_TIMEOUT)
        if self.is_recording:
            self.actions.append(action)
        return action

    async def type_text(self, selector: str, text: str) -> ActionCreate:
        """텍스트 입력"""
        if not self.page:
            raise RuntimeError("Browser not started")

        print(f"⌨️ Typing into {selector}: {text}")
        await self.page.wait_for_selector(selector, state="visible")
        await self.page.fill(selector, text)

        action = ActionCreate(type="type", selector=selector, value=text, timeout=settings.PLAYWRIGHT_TIMEOUT)
        if self.is_recording:
            self.actions.append(action)
        return action

    async def wait(self, milliseconds: int) -> ActionCreate:
        """대기"""
        print(f"⏱️ Waiting {milliseconds}ms")
        await asyncio.sleep(milliseconds / 1000)

        action = ActionCreate(type="wait", timeout=milliseconds)
        if self.is_recording:
            self.actions.append(action)
        return action

    # -------------------------------------------------------------------------
    # Assertion 자동 제안
    # -------------------------------------------------------------------------

    async def suggest_assertions(self, selector: str) -> List[AssertionSuggestion]:
        """
        특정 요소에 대한 Assertion 자동 제안

        Args:
            selector: 검증 대상 셀렉터

        Returns:
            제안된 Assertion 목록
        """
        if not self.page:
            return []

        suggestions = []

        try:
            element = await self.page.query_selector(selector)
            if not element:
                return []

            # 1. 요소 존재 Assertion
            suggestions.append(AssertionSuggestion(
                assertion_type="is_visible",
                selector=selector,
                expected=True,
                description=f"'{selector}' 요소가 화면에 보이는지 확인",
            ))

            # 2. 텍스트 Assertion (텍스트가 있는 경우)
            text = (await element.text_content() or "").strip()
            if text:
                suggestions.append(AssertionSuggestion(
                    assertion_type="has_text",
                    selector=selector,
                    expected=text[:100],
                    description=f"텍스트 '{text[:30]}...' 포함 확인",
                ))

            # 3. 속성 Assertion (value가 있는 input)
            tag = await element.evaluate("el => el.tagName.toLowerCase()")
            if tag in ("input", "textarea", "select"):
                value = await element.input_value()
                if value:
                    suggestions.append(AssertionSuggestion(
                        assertion_type="has_value",
                        selector=selector,
                        expected=value,
                        description=f"입력값 '{value[:30]}' 확인",
                    ))

            # 4. URL Assertion (현재 URL 기반)
            current_url = self.page.url
            suggestions.append(AssertionSuggestion(
                assertion_type="url_contains",
                selector="page",
                expected=current_url,
                description=f"현재 URL이 '{current_url[:50]}' 인지 확인",
            ))

        except Exception as e:
            print(f"⚠️ Suggestion error: {e}")

        return suggestions

    async def snapshot_dom(self, selector: str = "body") -> Dict[str, Any]:
        """
        DOM 스냅샷 캡처 (Assertion 기준값 수집용)

        Returns:
            텍스트, 속성, 자식 수 등 DOM 상태
        """
        if not self.page:
            return {}

        try:
            return await self.page.evaluate("""
                (selector) => {
                    const el = document.querySelector(selector);
                    if (!el) return {};
                    return {
                        text: el.textContent.trim().slice(0, 200),
                        children_count: el.children.length,
                        is_visible: el.offsetParent !== null,
                        class_list: Array.from(el.classList),
                    };
                }
            """, selector)
        except Exception:
            return {}

    # -------------------------------------------------------------------------
    # 유틸리티
    # -------------------------------------------------------------------------

    async def get_screenshot_base64(self) -> str:
        """현재 페이지 스크린샷을 Base64로 반환"""
        if not self.page:
            raise RuntimeError("Browser not started")
        screenshot_bytes = await self.page.screenshot(type="png")
        return base64.b64encode(screenshot_bytes).decode("utf-8")

    async def get_page_info(self) -> Dict[str, Any]:
        """현재 페이지 정보 반환"""
        if not self.page:
            return {}
        return {
            "url": self.page.url,
            "title": await self.page.title(),
            "viewport": self.page.viewport_size,
        }
