"""
WebSocket Routes
Phase 0: 실시간 화면 스트리밍 엔드포인트
"""
from fastapi import APIRouter, WebSocket
from app.engines.streamer import get_streamer

router = APIRouter()


@router.websocket("/stream")
async def websocket_stream(websocket: WebSocket):
    """
    실시간 화면 스트리밍 WebSocket

    클라이언트 → 서버 명령:
        {"type": "ping"}
        {"type": "navigate", "data": {"url": "https://..."}}
        {"type": "click", "data": {"selector": "#btn"}}
        {"type": "type", "data": {"selector": "#input", "text": "hello"}}
        {"type": "screenshot"}

    서버 → 클라이언트 메시지:
        {"type": "connected", "data": {...}}
        {"type": "screenshot", "data": {"image": "<base64>", "url": "...", ...}}
        {"type": "pong", "data": {"timestamp": "..."}}
        {"type": "command_result", "data": {"success": true, "action": "..."}}
        {"type": "error", "data": {"message": "..."}}
    """
    streamer = get_streamer()
    await streamer.handle_client(websocket)
