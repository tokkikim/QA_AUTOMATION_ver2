"""
WebSocket Screen Streaming Engine
Phase 0: 실시간 화면 스트리밍 (Control Center → Smart Agent)
"""
import asyncio
import base64
import json
from datetime import datetime
from typing import Optional, Set
from fastapi import WebSocket, WebSocketDisconnect
from app.engines.recorder import PlaywrightRecorder
from app.core.config import settings


class ConnectionManager:
    """WebSocket 연결 관리자"""

    def __init__(self):
        self.active_connections: Set[WebSocket] = set()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self.active_connections.add(websocket)
        print(f"🔌 Client connected. Total: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket) -> None:
        self.active_connections.discard(websocket)
        print(f"🔌 Client disconnected. Total: {len(self.active_connections)}")

    async def send(self, websocket: WebSocket, message: dict) -> None:
        """단일 클라이언트에 메시지 전송"""
        try:
            await websocket.send_text(json.dumps(message))
        except Exception:
            self.disconnect(websocket)

    async def broadcast(self, message: dict) -> None:
        """모든 연결된 클라이언트에 브로드캐스트"""
        disconnected = set()
        for ws in self.active_connections.copy():
            try:
                await ws.send_text(json.dumps(message))
            except Exception:
                disconnected.add(ws)

        for ws in disconnected:
            self.disconnect(ws)


class ScreenStreamer:
    """
    실시간 화면 스트리밍 엔진

    기능:
    - Playwright 페이지 스크린샷을 WebSocket으로 스트리밍
    - 변경된 영역만 전송하는 최적화 (Phase 1)
    - 클라이언트로부터 제어 명령 수신
    """

    def __init__(self, recorder: PlaywrightRecorder):
        self.recorder = recorder
        self.manager = ConnectionManager()
        self.is_streaming = False
        self._stream_task: Optional[asyncio.Task] = None
        self.fps = 10  # 초당 프레임 수

    async def start_streaming(self) -> None:
        """스트리밍 시작"""
        if self.is_streaming:
            return

        self.is_streaming = True
        self._stream_task = asyncio.create_task(self._stream_loop())
        print(f"📡 Streaming started ({self.fps} FPS)")

    async def stop_streaming(self) -> None:
        """스트리밍 중지"""
        self.is_streaming = False
        if self._stream_task:
            self._stream_task.cancel()
            try:
                await self._stream_task
            except asyncio.CancelledError:
                pass
            self._stream_task = None
        print("📡 Streaming stopped")

    async def _stream_loop(self) -> None:
        """스크린샷 캡처 및 브로드캐스트 루프"""
        interval = 1.0 / self.fps

        while self.is_streaming:
            if not self.manager.active_connections:
                # 연결된 클라이언트 없으면 대기
                await asyncio.sleep(0.5)
                continue

            try:
                # 스크린샷 캡처
                if self.recorder.page:
                    screenshot_b64 = await self.recorder.get_screenshot_base64()
                    page_info = await self.recorder.get_page_info()

                    message = {
                        "type": "screenshot",
                        "data": {
                            "image": screenshot_b64,
                            "url": page_info.get("url", ""),
                            "title": page_info.get("title", ""),
                            "timestamp": datetime.now().isoformat(),
                        }
                    }

                    await self.manager.broadcast(message)

            except Exception as e:
                print(f"⚠️ Stream error: {e}")

            await asyncio.sleep(interval)

    async def handle_client(self, websocket: WebSocket) -> None:
        """
        WebSocket 클라이언트 핸들러

        클라이언트로부터 제어 명령을 수신하고 응답합니다.
        """
        await self.manager.connect(websocket)

        # 연결 환영 메시지
        await self.manager.send(websocket, {
            "type": "connected",
            "data": {
                "message": "VeriFlow Screen Streaming Connected",
                "fps": self.fps,
                "timestamp": datetime.now().isoformat(),
            }
        })

        try:
            while True:
                # 클라이언트 명령 수신
                raw = await websocket.receive_text()
                command = json.loads(raw)

                await self._handle_command(websocket, command)

        except WebSocketDisconnect:
            self.manager.disconnect(websocket)
        except Exception as e:
            print(f"⚠️ WebSocket error: {e}")
            self.manager.disconnect(websocket)

    async def _handle_command(self, websocket: WebSocket, command: dict) -> None:
        """
        클라이언트 명령 처리

        지원 명령:
        - click: 요소 클릭
        - type: 텍스트 입력
        - navigate: URL 이동
        - screenshot: 즉시 스크린샷
        - ping: 연결 확인
        """
        cmd_type = command.get("type")
        data = command.get("data", {})

        try:
            if cmd_type == "ping":
                await self.manager.send(websocket, {
                    "type": "pong",
                    "data": {"timestamp": datetime.now().isoformat()}
                })

            elif cmd_type == "navigate":
                url = data.get("url")
                if url:
                    await self.recorder.navigate(url)
                    await self.manager.send(websocket, {
                        "type": "command_result",
                        "data": {"success": True, "action": "navigate", "url": url}
                    })

            elif cmd_type == "click":
                selector = data.get("selector")
                if selector:
                    await self.recorder.click(selector)
                    await self.manager.send(websocket, {
                        "type": "command_result",
                        "data": {"success": True, "action": "click", "selector": selector}
                    })

            elif cmd_type == "type":
                selector = data.get("selector")
                text = data.get("text", "")
                if selector:
                    await self.recorder.type_text(selector, text)
                    await self.manager.send(websocket, {
                        "type": "command_result",
                        "data": {"success": True, "action": "type", "selector": selector}
                    })

            elif cmd_type == "screenshot":
                screenshot_b64 = await self.recorder.get_screenshot_base64()
                await self.manager.send(websocket, {
                    "type": "screenshot",
                    "data": {"image": screenshot_b64, "timestamp": datetime.now().isoformat()}
                })

            else:
                await self.manager.send(websocket, {
                    "type": "error",
                    "data": {"message": f"Unknown command: {cmd_type}"}
                })

        except Exception as e:
            await self.manager.send(websocket, {
                "type": "error",
                "data": {"message": str(e), "action": cmd_type}
            })


# 글로벌 인스턴스 (앱 라이프사이클에서 관리)
_recorder: Optional[PlaywrightRecorder] = None
_streamer: Optional[ScreenStreamer] = None


def get_streamer() -> ScreenStreamer:
    """스트리머 인스턴스 반환 (의존성 주입용)"""
    global _streamer
    if _streamer is None:
        raise RuntimeError("Streamer not initialized. Call init_streamer() first.")
    return _streamer


async def init_streamer(headless: bool = False) -> ScreenStreamer:
    """스트리머 초기화"""
    global _recorder, _streamer

    _recorder = PlaywrightRecorder()
    await _recorder.start_browser(headless=headless)

    _streamer = ScreenStreamer(_recorder)
    await _streamer.start_streaming()

    return _streamer


async def shutdown_streamer() -> None:
    """스트리머 종료"""
    global _recorder, _streamer

    if _streamer:
        await _streamer.stop_streaming()
        _streamer = None

    if _recorder:
        await _recorder.stop_browser()
        _recorder = None
