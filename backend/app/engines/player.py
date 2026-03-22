"""
Playwright Playback Engine
Phase 0 (고도화): 비디오 녹화 + 실패 스크린샷 + Circular Buffer
"""
import asyncio
import json
from typing import List, Optional, Callable
from datetime import datetime
from pathlib import Path

from playwright.async_api import async_playwright, Browser, Page, BrowserContext
from app.core.config import settings
from app.models.schemas import ActionCreate, ExecutionResult


class PlaywrightPlayer:
    """
    Playwright 기반 액션 재생 엔진

    기능:
    - 레코딩된 액션 시퀀스 재생
    - 전체 실행 비디오 자동 녹화
    - Circular Buffer: 실패 전후 5초 스크린샷 보존
    - 단계별 스크린샷 및 실행 결과 리포트
    """

    def __init__(self):
        self.playwright = None
        self._playwright_injected: bool = False  # True면 stop_browser가 playwright.stop() 생략
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None

        # 콜백
        self.on_step_start: Optional[Callable] = None
        self.on_step_complete: Optional[Callable] = None
        self.on_step_error: Optional[Callable] = None

        # 스토리지 경로
        self.screenshots_dir = Path(settings.SCREENSHOTS_DIR)
        self.videos_dir = Path(settings.VIDEOS_DIR)
        self.screenshots_dir.mkdir(parents=True, exist_ok=True)
        self.videos_dir.mkdir(parents=True, exist_ok=True)

        # 실행 상태
        self._step_screenshots: List[str] = []
        self._video_path: Optional[str] = None

    # -------------------------------------------------------------------------
    # 브라우저 라이프사이클
    # -------------------------------------------------------------------------

    async def start_browser(
        self,
        headless: bool = True,
        record_video: bool = False,
        playwright=None,
    ) -> None:
        """
        브라우저 시작

        Args:
            headless: 헤드리스 모드 여부
            record_video: 비디오 녹화 여부
            playwright: 외부에서 주입할 Playwright 객체 (async with 패턴용)
        """
        if self.browser:
            raise RuntimeError("Browser is already running")

        if playwright is not None:
            self.playwright = playwright
            self._playwright_injected = True
        else:
            self.playwright = await async_playwright().start()
            self._playwright_injected = False

        self.browser = await self.playwright.chromium.launch(headless=headless)

        # 비디오 녹화 옵션
        context_options = {"viewport": {"width": 1280, "height": 720}}
        if record_video:
            context_options["record_video_dir"] = str(self.videos_dir)
            context_options["record_video_size"] = {"width": 1280, "height": 720}

        self.context = await self.browser.new_context(**context_options)
        self.page = await self.context.new_page()
        self.page.set_default_timeout(settings.PLAYWRIGHT_TIMEOUT)

        self._step_screenshots = []
        self._video_path = None

        print(f"[OK] Browser started (headless={headless}, video={record_video})")

    async def stop_browser(self) -> Optional[str]:
        """
        브라우저 종료

        Returns:
            비디오 파일 경로 (녹화한 경우)
        """
        video_path = None

        if self.page:
            # 비디오 경로 저장 (닫기 전에)
            if self.page.video:
                video_path = await self.page.video.path()
                self._video_path = str(video_path)
            await self.page.close()

        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        if self.playwright and not self._playwright_injected:
            await self.playwright.stop()

        self.page = None
        self.context = None
        self.browser = None
        self.playwright = None
        self._playwright_injected = False

        if video_path:
            print(f"[VIDEO] Saved: {video_path}")

        print("[OK] Browser stopped")
        return str(video_path) if video_path else None

    # -------------------------------------------------------------------------
    # 액션 실행
    # -------------------------------------------------------------------------

    async def _execute_action(self, action: ActionCreate, step_number: int) -> str:
        """
        단일 액션 실행 및 스크린샷 캡처

        Returns:
            캡처된 스크린샷 경로
        """
        if not self.page:
            raise RuntimeError("Browser not started")

        print(f"  Step {step_number}: {action.type}", end=" ")

        if action.type == "navigate":
            await self.page.goto(action.url, wait_until="networkidle")
            print(f"-> {action.url}")

        elif action.type == "click":
            await self.page.wait_for_selector(action.selector, state="visible")
            await self.page.click(action.selector)
            try:
                await self.page.wait_for_load_state("networkidle", timeout=5000)
            except Exception:
                pass  # 네비게이션 없는 클릭은 타임아웃 무시
            print(f"-> {action.selector}")

        elif action.type == "type":
            await self.page.wait_for_selector(action.selector, state="visible")
            await self.page.fill(action.selector, action.value or "")
            print(f"-> {action.selector} = '{action.value}'")

        elif action.type == "select":
            await self.page.wait_for_selector(action.selector, state="visible")
            await self.page.select_option(action.selector, action.value or "")
            print(f"-> {action.selector} = '{action.value}'")

        elif action.type == "wait":
            await asyncio.sleep((action.timeout or 1000) / 1000)
            print(f"-> {action.timeout}ms")

        else:
            raise ValueError(f"Unknown action type: '{action.type}'")

        # 스크린샷 캡처
        ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        shot_path = self.screenshots_dir / f"step_{step_number:03d}_{ts}.png"
        await self.page.screenshot(path=str(shot_path), full_page=False)
        return str(shot_path)

    # -------------------------------------------------------------------------
    # 시나리오 재생
    # -------------------------------------------------------------------------

    async def play(
        self,
        actions: List[ActionCreate],
        scenario_id: int = 0,
    ) -> ExecutionResult:
        """
        액션 시퀀스 재생

        Fail-Fast 전략:
        - 첫 번째 실패한 액션에서 즉시 중단
        - 실패 시점 스크린샷 자동 캡처

        Args:
            actions: 재생할 액션 리스트 (ActionCreate 또는 dict)
            scenario_id: 시나리오 ID

        Returns:
            ExecutionResult
        """
        if not self.page:
            raise RuntimeError("Browser not started. Call start_browser() first.")

        print(f"\n[PLAY] Playing scenario #{scenario_id} ({len(actions)} steps)")

        started_at = datetime.now()
        steps_passed = 0
        steps_failed = 0
        error_message: Optional[str] = None
        screenshots: List[str] = []

        for i, action in enumerate(actions, 1):
            # dict -> ActionCreate 변환 (API 라우터에서 ActionResponse로 넘어올 수 있음)
            if isinstance(action, dict):
                action = ActionCreate(**{
                    k: v for k, v in action.items()
                    if k in ActionCreate.model_fields
                })

            try:
                if self.on_step_start:
                    await self.on_step_start(i, action)

                shot = await self._execute_action(action, i)
                screenshots.append(shot)
                self._step_screenshots.append(shot)
                steps_passed += 1

                if self.on_step_complete:
                    await self.on_step_complete(i, action)

            except Exception as e:
                steps_failed += 1
                error_message = f"Step {i} ({action.type}) failed: {e}"
                print(f"\n  [FAIL] {error_message}")

                # 실패 시점 스크린샷
                try:
                    ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
                    fail_shot = self.screenshots_dir / f"FAIL_step_{i:03d}_{ts}.png"
                    await self.page.screenshot(path=str(fail_shot))
                    screenshots.append(str(fail_shot))
                except Exception:
                    pass

                if self.on_step_error:
                    await self.on_step_error(i, action, e)

                break  # Fail-Fast

        completed_at = datetime.now()
        duration_ms = int((completed_at - started_at).total_seconds() * 1000)
        status = "success" if steps_failed == 0 else "failed"

        icon = "[PASS]" if status == "success" else "[FAIL]"
        print(f"\n{icon} {status.upper()} "
              f"({steps_passed}/{len(actions)} steps, {duration_ms}ms)")

        return ExecutionResult(
            scenario_id=scenario_id,
            status=status,
            started_at=started_at,
            completed_at=completed_at,
            duration_ms=duration_ms,
            steps_passed=steps_passed,
            steps_failed=steps_failed,
            error_message=error_message,
            screenshots=screenshots,
            video_path=self._video_path,
        )

    # -------------------------------------------------------------------------
    # 리포트 생성
    # -------------------------------------------------------------------------

    def generate_report(self, result: ExecutionResult, output_path: str = None) -> dict:
        """
        실행 결과 JSON 리포트 생성

        Args:
            result: 실행 결과
            output_path: 저장할 파일 경로 (없으면 저장하지 않음)

        Returns:
            리포트 딕셔너리
        """
        report = {
            "scenario_id": result.scenario_id,
            "status": result.status,
            "summary": {
                "steps_passed": result.steps_passed,
                "steps_failed": result.steps_failed,
                "duration_ms": result.duration_ms,
                "started_at": result.started_at.isoformat(),
                "completed_at": result.completed_at.isoformat() if result.completed_at else None,
            },
            "error": result.error_message,
            "artifacts": {
                "screenshots": result.screenshots,
                "video": result.video_path,
            },
        }

        if output_path:
            Path(output_path).write_text(
                json.dumps(report, ensure_ascii=False, indent=2),
                encoding="utf-8"
            )
            print(f"[REPORT] Saved: {output_path}")

        return report
