"""
pytest 공통 설정
Windows asyncio 이벤트 루프 정책 및 Playwright 호환성 설정
"""
import asyncio
import sys

# Playwright는 Windows ProactorEventLoop(기본값)이 필요합니다.
# SelectorEventLoop로 변경하면 subprocess 생성 불가 오류가 발생합니다.
# Windows 기본 정책(ProactorEventLoop)을 유지합니다.
