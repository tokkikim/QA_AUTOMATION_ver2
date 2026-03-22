#!/usr/bin/env python3
"""
VeriFlow CLI — Scenario Runner for CI/CD Integration
Usage:
    python scripts/cli.py run --scenario <id> [options]
    python scripts/cli.py list
    python scripts/cli.py demo
"""
import argparse
import asyncio
import json
import sys

# Windows 터미널 UTF-8 출력
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
from pathlib import Path

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.engines.player import PlaywrightPlayer
from app.engines.assertion import AssertionEngine, AssertionDef
from app.models.schemas import ActionCreate


# ─────────────────────────────────────────────────────────────────
# Built-in demo scenarios (no server required)
# ─────────────────────────────────────────────────────────────────

DEMO_SCENARIOS = {
    "example-text": {
        "name": "Example.com 텍스트 검증",
        "actions": [
            {"type": "navigate", "url": "https://example.com"},
        ],
        "assertions": [
            {"type": "is_visible", "selector": "h1", "expected": True, "description": "제목 가시성"},
            {"type": "has_text", "selector": "h1", "expected": "Example Domain", "description": "텍스트 확인"},
            {"type": "url_contains", "expected": "example.com", "description": "URL 확인"},
        ],
    },
    "example-click": {
        "name": "Example.com 링크 클릭",
        "actions": [
            {"type": "navigate", "url": "https://example.com"},
            {"type": "click", "selector": "a"},
        ],
        "assertions": [
            {"type": "url_contains", "expected": "iana.org", "description": "이동 후 URL 확인"},
            {"type": "is_visible", "selector": "h1", "description": "새 페이지 제목 존재"},
        ],
    },
    "httpbin-form": {
        "name": "httpbin.org 폼 입력 검증",
        "actions": [
            {"type": "navigate", "url": "https://httpbin.org/forms/post"},
            {"type": "wait", "timeout": 500},
            {"type": "type", "selector": "input[name='custname']", "value": "VeriFlow QA"},
            {"type": "type", "selector": "input[name='custtel']", "value": "010-1234-5678"},
            {"type": "type", "selector": "input[name='custemail']", "value": "qa@veriflow.io"},
        ],
        "assertions": [
            {"type": "has_value", "selector": "input[name='custname']", "expected": "VeriFlow QA", "description": "이름 입력 확인"},
            {"type": "has_value", "selector": "input[name='custtel']", "expected": "010-1234-5678", "description": "전화번호 입력 확인"},
            {"type": "url_contains", "expected": "httpbin.org", "description": "URL 확인"},
        ],
    },
}


# ─────────────────────────────────────────────────────────────────
# Core runner
# ─────────────────────────────────────────────────────────────────

async def run_scenario_local(
    scenario: dict,
    headless: bool = True,
    video: bool = False,
    report_path: str = None,
) -> dict:
    """Run a scenario dict locally (no API server needed)."""
    player = PlaywrightPlayer()

    print(f"\n[RUN] 시나리오: {scenario['name']}")
    print(f"   액션: {len(scenario['actions'])}개  |  Assertion: {len(scenario.get('assertions', []))}개")
    print(f"   헤드리스: {headless}  |  비디오: {video}\n")

    await player.start_browser(headless=headless, record_video=video)

    actions = [
        ActionCreate(**{k: v for k, v in a.items() if k in ActionCreate.model_fields})
        for a in scenario["actions"]
    ]

    result = await player.play(actions, scenario_id=0)

    # Run assertions
    assertion_results = []
    assertions_passed = 0
    assertions_failed = 0

    if scenario.get("assertions") and player.page:
        from app.engines.assertion import AssertionEngine, AssertionDef
        engine = AssertionEngine(player.page)

        for a_def in scenario["assertions"]:
            ad = AssertionDef(**{k: v for k, v in a_def.items() if k in AssertionDef.__dataclass_fields__})
            ar = await engine.run(ad)
            assertion_results.append(ar)

            icon = "[OK]" if ar.passed else "[FAIL]"
            print(f"  {icon} [{ar.assertion_type}] {ar.description or ar.selector}")
            if not ar.passed:
                print(f"      -> {ar.error_message}")
                assertions_failed += 1
            else:
                assertions_passed += 1

    video_path = await player.stop_browser()

    # Build final result
    overall_status = result.status
    if assertions_failed > 0:
        overall_status = "failed"

    summary = {
        "name": scenario["name"],
        "status": overall_status,
        "steps_passed": result.steps_passed,
        "steps_failed": result.steps_failed,
        "assertions_passed": assertions_passed,
        "assertions_failed": assertions_failed,
        "duration_ms": result.duration_ms,
        "error_message": result.error_message,
        "screenshots": result.screenshots,
        "video_path": video_path,
        "assertion_results": [
            {
                "passed": ar.passed,
                "type": ar.assertion_type,
                "description": ar.description,
                "expected": str(ar.expected),
                "actual": str(ar.actual),
                "error": ar.error_message,
            }
            for ar in assertion_results
        ],
    }

    if report_path:
        Path(report_path).write_text(
            json.dumps(summary, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"\n[REPORT] 저장: {report_path}")

    return summary


# ─────────────────────────────────────────────────────────────────
# CLI commands
# ─────────────────────────────────────────────────────────────────

def cmd_list(args):
    """List available demo scenarios."""
    print("\n[LIST] 빌트인 데모 시나리오:\n")
    for key, s in DEMO_SCENARIOS.items():
        print(f"  {key:<20}  {s['name']}")
    print()


def cmd_demo(args):
    """Run all demo scenarios."""
    results = []
    for key, scenario in DEMO_SCENARIOS.items():
        result = asyncio.run(run_scenario_local(
            scenario,
            headless=not args.headed,
            video=args.video,
            report_path=f"report_{key}.json" if args.report else None,
        ))
        results.append((key, result["status"]))
        print()

    print("\n" + "=" * 50)
    print("데모 실행 결과 요약")
    print("=" * 50)
    all_passed = True
    for key, status in results:
        icon = "[PASS]" if status == "success" else "[FAIL]"
        print(f"  {icon} {key:<20} {status}")
        if status != "success":
            all_passed = False

    print()
    sys.exit(0 if all_passed else 1)


def cmd_run(args):
    """Run a specific demo scenario by key."""
    if args.scenario not in DEMO_SCENARIOS:
        print(f"[ERROR] 알 수 없는 시나리오: '{args.scenario}'")
        print(f"   사용 가능: {', '.join(DEMO_SCENARIOS.keys())}")
        sys.exit(1)

    scenario = DEMO_SCENARIOS[args.scenario]
    result = asyncio.run(run_scenario_local(
        scenario,
        headless=not args.headed,
        video=args.video,
        report_path=args.report,
    ))

    print()
    if result["status"] == "success":
        print("[PASS] PASSED")
        sys.exit(0)
    else:
        print("[FAIL] FAILED")
        sys.exit(1)


def cmd_file(args):
    """Run a scenario from a JSON file."""
    path = Path(args.file)
    if not path.exists():
        print(f"❌ 파일을 찾을 수 없습니다: {args.file}")
        sys.exit(1)

    scenario = json.loads(path.read_text(encoding="utf-8"))
    result = asyncio.run(run_scenario_local(
        scenario,
        headless=not args.headed,
        video=args.video,
        report_path=args.report,
    ))

    print()
    sys.exit(0 if result["status"] == "success" else 1)


# ─────────────────────────────────────────────────────────────────
# Argument parser
# ─────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        prog="veriflow",
        description="VeriFlow CLI — No-Code QA 자동화 실행기",
    )

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--headed", action="store_true", help="브라우저 UI 표시 (기본: 헤드리스)")
    common.add_argument("--video", action="store_true", help="실행 비디오 녹화")
    common.add_argument("--report", metavar="PATH", help="JSON 리포트 저장 경로")

    sub = parser.add_subparsers(dest="command", required=True)

    # list
    sub.add_parser("list", help="빌트인 시나리오 목록")

    # demo
    p_demo = sub.add_parser("demo", help="모든 데모 시나리오 실행", parents=[common])

    # run
    p_run = sub.add_parser("run", help="특정 시나리오 실행", parents=[common])
    p_run.add_argument("--scenario", "-s", required=True, help="시나리오 키 (예: example-text)")

    # file
    p_file = sub.add_parser("file", help="JSON 파일로 시나리오 실행", parents=[common])
    p_file.add_argument("file", help="시나리오 JSON 파일 경로")

    args = parser.parse_args()

    dispatch = {
        "list": cmd_list,
        "demo": cmd_demo,
        "run": cmd_run,
        "file": cmd_file,
    }
    dispatch[args.command](args)


if __name__ == "__main__":
    main()
