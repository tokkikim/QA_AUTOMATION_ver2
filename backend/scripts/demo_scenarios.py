#!/usr/bin/env python3
"""
VeriFlow 데모 시나리오 3종
파일럿 사용자 온보딩 및 실제 사용 예시 시연용

실행:
    cd backend
    python scripts/demo_scenarios.py
"""
import asyncio
import json
import sys
from pathlib import Path

# Windows 터미널 UTF-8 출력
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.engines.player import PlaywrightPlayer
from app.engines.assertion import AssertionEngine, AssertionDef
from app.models.schemas import ActionCreate


async def run(name: str, actions: list, assertions: list, headless: bool = True):
    player = PlaywrightPlayer()
    print(f"\n{'=' * 60}")
    print(f"[>>] {name}")
    print(f"{'=' * 60}")

    await player.start_browser(headless=headless, record_video=True)

    action_objs = [
        ActionCreate(**{k: v for k, v in a.items() if k in ActionCreate.model_fields})
        for a in actions
    ]
    result = await player.play(action_objs, scenario_id=0)

    passed = 0
    failed = 0
    if player.page and assertions:
        engine = AssertionEngine(player.page)
        for a_def in assertions:
            ad = AssertionDef(**a_def)
            ar = await engine.run(ad)
            icon = "[OK]" if ar.passed else "[FAIL]"
            print(f"  {icon} [{ar.assertion_type}] {ar.description or ar.selector or ''}")
            if not ar.passed:
                print(f"       -> {ar.error_message}")
                failed += 1
            else:
                passed += 1

    video_path = await player.stop_browser()

    overall = "success" if result.steps_failed == 0 and failed == 0 else "failed"
    icon = "[PASS]" if overall == "success" else "[FAIL]"
    print(f"\n{icon} {overall.upper()} | 스텝 {result.steps_passed}/{len(actions)} 통과 | "
          f"Assertion {passed}/{passed + failed} 통과 | {result.duration_ms}ms")
    if video_path:
        print(f"   [VIDEO] {video_path}")

    return overall


async def scenario_a_ecommerce_search():
    """
    시나리오 A: 이커머스 검색 & 결과 검증
    대상: books.toscrape.com (스크래핑 허용 교육 사이트)
    목적: 검색 → 결과 페이지 텍스트/URL 검증 패턴 시연
    """
    actions = [
        {"type": "navigate", "url": "https://books.toscrape.com"},
        {"type": "wait", "timeout": 1000},
    ]
    assertions = [
        {
            "type": "is_visible",
            "selector": "article.product_pod",
            "expected": True,
            "description": "상품 목록이 표시되는지 확인",
        },
        {
            "type": "has_text",
            "selector": "h1",
            "expected": "All products",
            "description": "페이지 제목 확인",
        },
        {
            "type": "url_contains",
            "expected": "books.toscrape.com",
            "description": "정상 사이트 접속 확인",
        },
        {
            "type": "is_visible",
            "selector": "div.side_categories",
            "expected": True,
            "description": "카테고리 사이드바 확인",
        },
    ]
    return await run(
        "시나리오 A: 이커머스 상품 목록 검증",
        actions,
        assertions,
    )


async def scenario_b_form_input():
    """
    시나리오 B: 폼 입력 & 값 검증
    대상: httpbin.org/forms/post (공용 테스트 폼)
    목적: 폼 입력 → has_value assertion 패턴 시연

    주의: httpbin 폼의 size는 <select>가 아닌 radio button임
    """
    actions = [
        {"type": "navigate", "url": "https://httpbin.org/forms/post"},
        {"type": "wait", "timeout": 1000},
        {"type": "type", "selector": "input[name='custname']", "value": "홍길동"},
        {"type": "type", "selector": "input[name='custtel']", "value": "010-1234-5678"},
        {"type": "type", "selector": "input[name='custemail']", "value": "test@veriflow.io"},
    ]
    assertions = [
        {
            "type": "has_value",
            "selector": "input[name='custname']",
            "expected": "홍길동",
            "description": "이름 입력값 검증",
        },
        {
            "type": "has_value",
            "selector": "input[name='custtel']",
            "expected": "010-1234-5678",
            "description": "전화번호 입력값 검증",
        },
        {
            "type": "has_value",
            "selector": "input[name='custemail']",
            "expected": "test@veriflow.io",
            "description": "이메일 입력값 검증",
        },
        {
            "type": "url_contains",
            "expected": "httpbin.org",
            "description": "페이지 URL 확인",
        },
    ]
    return await run(
        "시나리오 B: 폼 입력 & 값 검증",
        actions,
        assertions,
    )


async def scenario_c_navigation_flow():
    """
    시나리오 C: 다중 페이지 네비게이션 & 상태 검증
    대상: example.com → iana.org
    목적: 클릭 → URL 변경 → 새 페이지 상태 검증 패턴 시연
    """
    actions = [
        {"type": "navigate", "url": "https://example.com"},
        {"type": "wait", "timeout": 500},
        {"type": "click", "selector": "a"},
    ]
    assertions = [
        {
            "type": "url_contains",
            "expected": "iana.org",
            "description": "클릭 후 IANA 사이트로 이동 확인",
        },
        {
            "type": "is_visible",
            "selector": "h1",
            "expected": True,
            "description": "새 페이지 제목 요소 존재 확인",
        },
    ]
    return await run(
        "시나리오 C: 링크 클릭 → 페이지 이동 검증",
        actions,
        assertions,
    )


async def main():
    print("VeriFlow 데모 시나리오 실행")
    print("파일럿 사용자를 위한 실제 사용 예시 3종")

    results = []
    results.append(("A: 이커머스 상품 목록 검증", await scenario_a_ecommerce_search()))
    results.append(("B: 폼 입력 & 값 검증", await scenario_b_form_input()))
    results.append(("C: 링크 클릭 -> 페이지 이동 검증", await scenario_c_navigation_flow()))

    print(f"\n{'=' * 60}")
    print("전체 데모 실행 결과")
    print(f"{'=' * 60}")
    all_passed = True
    for name, status in results:
        icon = "[PASS]" if status == "success" else "[FAIL]"
        print(f"  {icon} {name}")
        if status != "success":
            all_passed = False

    print()
    if all_passed:
        print("모든 데모 시나리오 통과!")
    else:
        print("일부 시나리오 실패 -- 로그를 확인하세요.")

    sys.exit(0 if all_passed else 1)


if __name__ == "__main__":
    asyncio.run(main())
