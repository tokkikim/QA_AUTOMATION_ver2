"""
Assertion Engine
Phase 0: 4가지 기본 검증 타입 구현

타입:
  is_visible   - 요소 존재/가시성
  has_text     - 텍스트 포함/일치
  has_attribute - 속성 값 검증
  calculation  - 비즈니스 로직 수식 검증
"""
from dataclasses import dataclass, field
from typing import Optional, Any, Dict, List
from playwright.async_api import Page


@dataclass
class AssertionDef:
    """Assertion 정의"""
    type: str                           # is_visible | has_text | has_attribute | calculation
    selector: Optional[str] = None      # 대상 요소 셀렉터
    expected: Optional[Any] = None      # 기대값
    attribute: Optional[str] = None     # has_attribute 전용: 속성 이름
    formula: Optional[str] = None       # calculation 전용: 수식 문자열
    tolerance: float = 0.01             # calculation 전용: 허용 오차
    description: str = ""


@dataclass
class AssertionResult:
    """Assertion 실행 결과"""
    passed: bool
    assertion_type: str
    selector: Optional[str]
    expected: Optional[Any]
    actual: Optional[Any]
    description: str
    error_message: Optional[str] = None


class AssertionEngine:
    """
    4가지 기본 Assertion 실행 엔진

    사용법:
        engine = AssertionEngine(page)
        result = await engine.run(AssertionDef(
            type="has_text",
            selector="#welcome",
            expected="로그인 성공",
        ))
    """

    def __init__(self, page: Page):
        self.page = page

    async def run(self, assertion: AssertionDef) -> AssertionResult:
        """
        단일 Assertion 실행

        Args:
            assertion: 실행할 Assertion 정의

        Returns:
            AssertionResult
        """
        dispatch = {
            "is_visible":    self._assert_is_visible,
            "has_text":      self._assert_has_text,
            "has_value":     self._assert_has_value,
            "has_attribute": self._assert_has_attribute,
            "url_contains":  self._assert_url_contains,
            "calculation":   self._assert_calculation,
        }

        handler = dispatch.get(assertion.type)
        if not handler:
            return AssertionResult(
                passed=False,
                assertion_type=assertion.type,
                selector=assertion.selector,
                expected=assertion.expected,
                actual=None,
                description=assertion.description,
                error_message=f"Unknown assertion type: '{assertion.type}'",
            )

        try:
            return await handler(assertion)
        except Exception as e:
            return AssertionResult(
                passed=False,
                assertion_type=assertion.type,
                selector=assertion.selector,
                expected=assertion.expected,
                actual=None,
                description=assertion.description,
                error_message=str(e),
            )

    async def run_all(self, assertions: List[AssertionDef]) -> List[AssertionResult]:
        """여러 Assertion 순차 실행"""
        return [await self.run(a) for a in assertions]

    # -------------------------------------------------------------------------
    # is_visible: 요소가 화면에 보이는지
    # -------------------------------------------------------------------------

    async def _assert_is_visible(self, a: AssertionDef) -> AssertionResult:
        """
        요소 가시성 검증

        expected: True (보여야 함) | False (숨겨져야 함)
        """
        expected_visible = a.expected if isinstance(a.expected, bool) else True

        element = await self.page.query_selector(a.selector)
        if not element:
            actual = False
        else:
            actual = await element.is_visible()

        passed = actual == expected_visible

        return AssertionResult(
            passed=passed,
            assertion_type="is_visible",
            selector=a.selector,
            expected=expected_visible,
            actual=actual,
            description=a.description or f"'{a.selector}' 가시성 = {expected_visible}",
            error_message=None if passed else f"Expected visible={expected_visible}, got {actual}",
        )

    # -------------------------------------------------------------------------
    # has_text: 요소 텍스트 검증
    # -------------------------------------------------------------------------

    async def _assert_has_text(self, a: AssertionDef) -> AssertionResult:
        """
        텍스트 검증

        expected: 문자열
          - "contains:" 접두사 → 포함 여부 (기본)
          - "equals:" 접두사 → 완전 일치
          - 접두사 없음 → 포함 여부
        """
        element = await self.page.query_selector(a.selector)
        if not element:
            return AssertionResult(
                passed=False,
                assertion_type="has_text",
                selector=a.selector,
                expected=a.expected,
                actual=None,
                description=a.description,
                error_message=f"Element '{a.selector}' not found",
            )

        actual_text = (await element.text_content() or "").strip()
        expected_str = str(a.expected)

        if expected_str.startswith("equals:"):
            target = expected_str[7:].strip()
            passed = actual_text == target
            mode = "equals"
        else:
            target = expected_str.removeprefix("contains:").strip()
            passed = target in actual_text
            mode = "contains"

        return AssertionResult(
            passed=passed,
            assertion_type="has_text",
            selector=a.selector,
            expected=f"[{mode}] {target}",
            actual=actual_text[:200],
            description=a.description or f"'{a.selector}' 텍스트 검증",
            error_message=None if passed else f"Text '{target}' not {mode} in '{actual_text[:80]}'",
        )

    # -------------------------------------------------------------------------
    # has_value: 입력 필드 값 검증
    # -------------------------------------------------------------------------

    async def _assert_has_value(self, a: AssertionDef) -> AssertionResult:
        """input/textarea/select 값 검증"""
        element = await self.page.query_selector(a.selector)
        if not element:
            return AssertionResult(
                passed=False,
                assertion_type="has_value",
                selector=a.selector,
                expected=a.expected,
                actual=None,
                description=a.description,
                error_message=f"Element '{a.selector}' not found",
            )

        actual = await element.input_value()
        passed = actual == str(a.expected)

        return AssertionResult(
            passed=passed,
            assertion_type="has_value",
            selector=a.selector,
            expected=a.expected,
            actual=actual,
            description=a.description or f"'{a.selector}' 값 검증",
            error_message=None if passed else f"Expected '{a.expected}', got '{actual}'",
        )

    # -------------------------------------------------------------------------
    # has_attribute: 요소 속성 검증
    # -------------------------------------------------------------------------

    async def _assert_has_attribute(self, a: AssertionDef) -> AssertionResult:
        """
        요소 속성 검증

        assertion.attribute: 속성 이름 (e.g. "href", "disabled", "class")
        assertion.expected: 기대 속성값
        """
        if not a.attribute:
            raise ValueError("'attribute' field is required for has_attribute assertion")

        element = await self.page.query_selector(a.selector)
        if not element:
            return AssertionResult(
                passed=False,
                assertion_type="has_attribute",
                selector=a.selector,
                expected=a.expected,
                actual=None,
                description=a.description,
                error_message=f"Element '{a.selector}' not found",
            )

        actual = await element.get_attribute(a.attribute)
        expected_str = str(a.expected) if a.expected is not None else None

        if expected_str is None:
            # 속성 존재 여부만 확인
            passed = actual is not None
        else:
            passed = actual == expected_str

        return AssertionResult(
            passed=passed,
            assertion_type="has_attribute",
            selector=a.selector,
            expected=f"[{a.attribute}] = {a.expected}",
            actual=f"[{a.attribute}] = {actual}",
            description=a.description or f"'{a.selector}' 속성 '{a.attribute}' 검증",
            error_message=None if passed else f"Attribute '{a.attribute}': expected '{expected_str}', got '{actual}'",
        )

    # -------------------------------------------------------------------------
    # url_contains: 현재 URL 검증
    # -------------------------------------------------------------------------

    async def _assert_url_contains(self, a: AssertionDef) -> AssertionResult:
        """현재 페이지 URL 검증"""
        actual_url = self.page.url
        expected_str = str(a.expected)

        if expected_str.startswith("equals:"):
            target = expected_str[7:].strip()
            passed = actual_url == target
            mode = "equals"
        else:
            target = expected_str.removeprefix("contains:").strip()
            passed = target in actual_url
            mode = "contains"

        return AssertionResult(
            passed=passed,
            assertion_type="url_contains",
            selector="page",
            expected=f"[{mode}] {target}",
            actual=actual_url,
            description=a.description or "URL 검증",
            error_message=None if passed else f"URL '{actual_url}' does not {mode} '{target}'",
        )

    # -------------------------------------------------------------------------
    # calculation: 비즈니스 로직 수식 검증 (Phase 1 핵심)
    # -------------------------------------------------------------------------

    async def _assert_calculation(self, a: AssertionDef) -> AssertionResult:
        """
        비즈니스 로직 수식 검증

        formula 형식: "INPUT_A + INPUT_B == OUTPUT"
        셀렉터에서 값을 읽어 수식을 계산하고, 결과가 expected_output 요소값과 일치하는지 확인

        AssertionDef 예시:
            formula = "원가 * (1 - 할인율/100)"
            selector = "#final-price"   (결과 표시 요소)
            expected = dict of {변수명: 셀렉터}  (입력값 소스)
            tolerance = 0.01

        구체적인 expected 구조:
            {
                "inputs": {
                    "원가": "#original-price",
                    "할인율": "#discount-rate"
                },
                "formula": "원가 * (1 - 할인율 / 100)",
                "output_selector": "#final-price"
            }
        """
        if not isinstance(a.expected, dict):
            raise ValueError("calculation assertion requires 'expected' as dict with 'inputs', 'formula', 'output_selector'")

        config = a.expected
        inputs_map: Dict[str, str] = config.get("inputs", {})
        formula: str = config.get("formula", a.formula or "")
        output_selector: str = config.get("output_selector", a.selector or "")

        if not formula or not output_selector:
            raise ValueError("calculation requires 'formula' and 'output_selector'")

        # 1. 입력값 수집
        variables: Dict[str, float] = {}
        for var_name, sel in inputs_map.items():
            el = await self.page.query_selector(sel)
            if not el:
                raise ValueError(f"Input element '{sel}' for variable '{var_name}' not found")

            raw = (await el.input_value() or await el.text_content() or "").strip()
            raw = raw.replace(",", "").replace("원", "").replace("%", "").strip()

            try:
                variables[var_name] = float(raw)
            except ValueError:
                raise ValueError(f"Cannot parse '{raw}' as number for variable '{var_name}'")

        # 2. 수식 계산 (안전한 eval)
        try:
            calculated = _safe_eval(formula, variables)
        except Exception as e:
            raise ValueError(f"Formula evaluation error: {e}")

        # 3. 출력값 읽기
        out_el = await self.page.query_selector(output_selector)
        if not out_el:
            raise ValueError(f"Output element '{output_selector}' not found")

        try:
            out_raw = (await out_el.input_value()).strip()
        except Exception:
            out_raw = (await out_el.text_content() or "").strip()
        out_raw = out_raw.replace(",", "").replace("원", "").replace("%", "").strip()

        try:
            actual_value = float(out_raw)
        except ValueError:
            raise ValueError(f"Cannot parse output '{out_raw}' as number")

        # 4. 비교 (허용 오차 적용)
        passed = abs(calculated - actual_value) <= a.tolerance

        return AssertionResult(
            passed=passed,
            assertion_type="calculation",
            selector=output_selector,
            expected=f"{formula} = {calculated:.4f} (±{a.tolerance})",
            actual=actual_value,
            description=a.description or f"비즈니스 로직 수식 검증: {formula}",
            error_message=None if passed else (
                f"Calculated={calculated:.4f}, Actual={actual_value:.4f}, "
                f"Diff={abs(calculated - actual_value):.4f} > tolerance={a.tolerance}"
            ),
        )


# -------------------------------------------------------------------------
# 안전한 수식 평가 (eval 대신 제한된 환경 사용)
# -------------------------------------------------------------------------

_ALLOWED_NAMES = {"abs", "round", "min", "max", "int", "float"}

def _safe_eval(formula: str, variables: Dict[str, float]) -> float:
    """
    변수와 기본 수학 연산만 허용하는 안전한 수식 평가

    Args:
        formula: 수식 문자열 (예: "원가 * (1 - 할인율 / 100)")
        variables: 변수명 → 값 매핑

    Returns:
        계산 결과 (float)
    """
    # 변수 이름을 영문으로 치환 (한글 변수명 지원)
    safe_formula = formula
    name_map: Dict[str, str] = {}
    for i, (var_name, value) in enumerate(variables.items()):
        safe_name = f"__v{i}__"
        safe_formula = safe_formula.replace(var_name, safe_name)
        name_map[safe_name] = value

    # 안전한 실행 환경
    safe_globals = {"__builtins__": {}}
    safe_globals.update({k: getattr(__builtins__, k, None) for k in _ALLOWED_NAMES if hasattr(__builtins__, k)})
    safe_globals.update(name_map)

    result = eval(safe_formula, safe_globals, {})  # noqa: S307
    return float(result)
