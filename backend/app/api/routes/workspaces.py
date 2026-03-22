"""
Workspace Routes
Phase 0: 워크스페이스 CRUD API
"""
from datetime import datetime
from typing import List
from fastapi import APIRouter, HTTPException
from app.models.schemas import (
    WorkspaceCreate,
    WorkspaceUpdate,
    WorkspaceResponse,
    SuccessResponse,
)

router = APIRouter()

# Phase 0: 인메모리 저장소 (Phase 1에서 DB로 교체)
_workspaces: dict = {}
_next_id = 1


@router.post("", response_model=WorkspaceResponse, status_code=201)
async def create_workspace(payload: WorkspaceCreate):
    """워크스페이스 생성"""
    global _next_id

    workspace = {
        "id": _next_id,
        "name": payload.name,
        "description": payload.description,
        "base_url": payload.base_url,
        "created_at": datetime.now(),
        "updated_at": datetime.now(),
        "scenario_count": 0,
    }

    _workspaces[_next_id] = workspace
    _next_id += 1

    return WorkspaceResponse(**workspace)


@router.get("", response_model=List[WorkspaceResponse])
async def list_workspaces():
    """워크스페이스 목록 조회"""
    return [WorkspaceResponse(**ws) for ws in _workspaces.values()]


@router.get("/{workspace_id}", response_model=WorkspaceResponse)
async def get_workspace(workspace_id: int):
    """워크스페이스 단건 조회"""
    if workspace_id not in _workspaces:
        raise HTTPException(status_code=404, detail="Workspace not found")

    return WorkspaceResponse(**_workspaces[workspace_id])


@router.put("/{workspace_id}", response_model=WorkspaceResponse)
async def update_workspace(workspace_id: int, payload: WorkspaceUpdate):
    """워크스페이스 수정"""
    if workspace_id not in _workspaces:
        raise HTTPException(status_code=404, detail="Workspace not found")

    ws = _workspaces[workspace_id]

    if payload.name is not None:
        ws["name"] = payload.name
    if payload.description is not None:
        ws["description"] = payload.description
    if payload.base_url is not None:
        ws["base_url"] = payload.base_url

    ws["updated_at"] = datetime.now()

    return WorkspaceResponse(**ws)


@router.delete("/{workspace_id}", response_model=SuccessResponse)
async def delete_workspace(workspace_id: int):
    """워크스페이스 삭제"""
    if workspace_id not in _workspaces:
        raise HTTPException(status_code=404, detail="Workspace not found")

    del _workspaces[workspace_id]

    return SuccessResponse(message=f"Workspace {workspace_id} deleted")
