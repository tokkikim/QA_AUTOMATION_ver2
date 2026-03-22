"""
API Integration Tests
Phase 0: Workspace / Scenario CRUD 검증
"""
import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app


@pytest.fixture
async def client():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac


# ============================================================================
# Health Check
# ============================================================================

@pytest.mark.asyncio
async def test_health(client):
    """헬스 체크 엔드포인트"""
    res = await client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert data["app"] == "VeriFlow"


# ============================================================================
# Workspace Tests
# ============================================================================

@pytest.mark.asyncio
async def test_create_workspace(client):
    """워크스페이스 생성"""
    res = await client.post("/api/workspaces", json={
        "name": "A 쇼핑몰",
        "description": "A 쇼핑몰 QA 자동화",
        "base_url": "https://shop-a.example.com",
    })
    assert res.status_code == 201
    data = res.json()
    assert data["name"] == "A 쇼핑몰"
    assert data["base_url"] == "https://shop-a.example.com"
    assert "id" in data
    assert "created_at" in data


@pytest.mark.asyncio
async def test_list_workspaces(client):
    """워크스페이스 목록 조회"""
    # 워크스페이스 2개 생성
    await client.post("/api/workspaces", json={
        "name": "WS1", "base_url": "https://ws1.example.com"
    })
    await client.post("/api/workspaces", json={
        "name": "WS2", "base_url": "https://ws2.example.com"
    })

    res = await client.get("/api/workspaces")
    assert res.status_code == 200
    data = res.json()
    assert isinstance(data, list)
    assert len(data) >= 2


@pytest.mark.asyncio
async def test_get_workspace(client):
    """워크스페이스 단건 조회"""
    create_res = await client.post("/api/workspaces", json={
        "name": "B 어드민", "base_url": "https://admin-b.example.com"
    })
    ws_id = create_res.json()["id"]

    res = await client.get(f"/api/workspaces/{ws_id}")
    assert res.status_code == 200
    assert res.json()["id"] == ws_id


@pytest.mark.asyncio
async def test_get_workspace_not_found(client):
    """존재하지 않는 워크스페이스 조회"""
    res = await client.get("/api/workspaces/99999")
    assert res.status_code == 404


@pytest.mark.asyncio
async def test_update_workspace(client):
    """워크스페이스 수정"""
    create_res = await client.post("/api/workspaces", json={
        "name": "Old Name", "base_url": "https://old.example.com"
    })
    ws_id = create_res.json()["id"]

    res = await client.put(f"/api/workspaces/{ws_id}", json={
        "name": "New Name"
    })
    assert res.status_code == 200
    assert res.json()["name"] == "New Name"
    assert res.json()["base_url"] == "https://old.example.com"  # 변경 안됨


@pytest.mark.asyncio
async def test_delete_workspace(client):
    """워크스페이스 삭제"""
    create_res = await client.post("/api/workspaces", json={
        "name": "To Delete", "base_url": "https://delete.example.com"
    })
    ws_id = create_res.json()["id"]

    res = await client.delete(f"/api/workspaces/{ws_id}")
    assert res.status_code == 200

    # 삭제 확인
    res = await client.get(f"/api/workspaces/{ws_id}")
    assert res.status_code == 404


# ============================================================================
# Scenario Tests
# ============================================================================

@pytest.mark.asyncio
async def test_create_scenario(client):
    """시나리오 생성"""
    res = await client.post("/api/scenarios", json={
        "name": "로그인 테스트",
        "description": "기본 로그인 플로우",
        "workspace_id": 1,
        "actions": [
            {"type": "navigate", "url": "https://example.com"},
            {"type": "wait", "timeout": 1000},
        ]
    })
    assert res.status_code == 201
    data = res.json()
    assert data["name"] == "로그인 테스트"
    assert len(data["actions"]) == 2
    assert data["actions"][0]["type"] == "navigate"


@pytest.mark.asyncio
async def test_list_scenarios_by_workspace(client):
    """워크스페이스별 시나리오 목록 조회"""
    # 워크스페이스 ID 1 시나리오
    await client.post("/api/scenarios", json={
        "name": "WS1 시나리오", "workspace_id": 1,
        "actions": [{"type": "navigate", "url": "https://ws1.example.com"}]
    })
    # 워크스페이스 ID 2 시나리오
    await client.post("/api/scenarios", json={
        "name": "WS2 시나리오", "workspace_id": 2,
        "actions": [{"type": "navigate", "url": "https://ws2.example.com"}]
    })

    res = await client.get("/api/scenarios?workspace_id=1")
    assert res.status_code == 200
    data = res.json()
    assert all(s["workspace_id"] == 1 for s in data)


@pytest.mark.asyncio
async def test_scenario_not_found(client):
    """존재하지 않는 시나리오 조회"""
    res = await client.get("/api/scenarios/99999")
    assert res.status_code == 404


@pytest.mark.asyncio
async def test_run_scenario(client):
    """
    시나리오 실행 테스트 (PlaywrightPlayer mock 사용)

    주의: httpx ASGITransport 내에서 실제 Playwright subprocess를 생성하면
    pytest-asyncio 이벤트 루프와 충돌이 발생합니다.
    API 레이어 로직만 검증하고, 실제 브라우저 테스트는 test_player.py에서 수행합니다.
    """
    from unittest.mock import AsyncMock, patch, MagicMock
    from app.models.schemas import ExecutionResult
    from datetime import datetime

    mock_result = ExecutionResult(
        scenario_id=1,
        status="success",
        started_at=datetime.now(),
        completed_at=datetime.now(),
        duration_ms=500,
        steps_passed=1,
        steps_failed=0,
        screenshots=[],
    )

    mock_player = MagicMock()
    mock_player.start_browser = AsyncMock()
    mock_player.play = AsyncMock(return_value=mock_result)
    mock_player.stop_browser = AsyncMock()
    mock_player.page = MagicMock()

    # 시나리오 생성
    create_res = await client.post("/api/scenarios", json={
        "name": "example.com 접속 테스트",
        "workspace_id": 1,
        "actions": [
            {"type": "navigate", "url": "https://example.com"},
        ]
    })
    scenario_id = create_res.json()["id"]

    # PlaywrightPlayer와 async_playwright를 mock으로 대체
    with patch("app.api.routes.scenarios.async_playwright") as mock_pw_ctx, \
         patch("app.api.routes.scenarios.PlaywrightPlayer", return_value=mock_player):
        mock_cm = AsyncMock()
        mock_cm.__aenter__ = AsyncMock(return_value=MagicMock())
        mock_cm.__aexit__ = AsyncMock(return_value=False)
        mock_pw_ctx.return_value = mock_cm

        # 시나리오 실행
        res = await client.post(f"/api/scenarios/{scenario_id}/run")

    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "success"
    assert data["steps_passed"] == 1
    assert data["steps_failed"] == 0
