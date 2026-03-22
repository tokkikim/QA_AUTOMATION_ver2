"""
UI Identity Card 테스트
Phase 0: 신분증 생성, 저장, 유사도 탐색 검증
"""
import os
import tempfile
import pytest
from app.engines.identity import (
    UIIdentityCard,
    SelectorSet,
    ElementContext,
    IdentityVault,
    generate_element_id,
)


@pytest.fixture
def vault():
    """각 테스트마다 독립된 임시 DB 사용"""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name

    v = IdentityVault(db_path=db_path)
    yield v

    # 정리
    try:
        os.remove(db_path)
    except OSError:
        pass


@pytest.fixture
def sample_card():
    context = ElementContext(
        parent_selector="form.login-form",
        text_content="로그인",
        tag_name="button",
        aria_label="로그인 버튼",
    )
    element_id = generate_element_id("#login-button", context)
    return UIIdentityCard(
        element_id=element_id,
        selectors=SelectorSet(
            primary="#login-button",
            fallback=["[data-testid='login']", "button.btn-primary"],
        ),
        context=context,
        confidence_score=1.0,
    )


def test_generate_element_id():
    """요소 ID 생성 - 동일 입력에 동일 ID"""
    context = ElementContext(tag_name="button", text_content="클릭")
    id1 = generate_element_id("#btn", context)
    id2 = generate_element_id("#btn", context)
    assert id1 == id2
    assert len(id1) == 12


def test_save_and_load(vault, sample_card):
    """신분증 저장 및 로드"""
    vault.save(sample_card, workspace_id=1, scenario_id=1)
    loaded = vault.load(sample_card.element_id)

    assert loaded is not None
    assert loaded.element_id == sample_card.element_id
    assert loaded.selectors.primary == "#login-button"
    assert loaded.selectors.fallback == ["[data-testid='login']", "button.btn-primary"]
    assert loaded.context.tag_name == "button"
    assert loaded.context.text_content == "로그인"


def test_save_updates_existing(vault, sample_card):
    """같은 ID 저장 시 업데이트"""
    vault.save(sample_card, workspace_id=1)

    # 수정
    sample_card.selectors.primary = "#new-login-button"
    sample_card.confidence_score = 0.9
    vault.save(sample_card, workspace_id=1)

    loaded = vault.load(sample_card.element_id)
    assert loaded.selectors.primary == "#new-login-button"
    assert loaded.confidence_score == 0.9


def test_load_not_found(vault):
    """존재하지 않는 신분증 조회"""
    result = vault.load("nonexistent_id")
    assert result is None


def test_load_by_workspace(vault):
    """워크스페이스별 신분증 목록"""
    # WS 1에 2개, WS 2에 1개
    for i in range(2):
        ctx = ElementContext(tag_name="a", text_content=f"링크{i}")
        card = UIIdentityCard(
            element_id=generate_element_id(f"#link{i}", ctx),
            selectors=SelectorSet(primary=f"#link{i}"),
            context=ctx,
        )
        vault.save(card, workspace_id=1)

    ctx = ElementContext(tag_name="input", text_content="검색")
    card2 = UIIdentityCard(
        element_id=generate_element_id("#search", ctx),
        selectors=SelectorSet(primary="#search"),
        context=ctx,
    )
    vault.save(card2, workspace_id=2)

    ws1_cards = vault.load_by_workspace(1)
    ws2_cards = vault.load_by_workspace(2)

    assert len(ws1_cards) == 2
    assert len(ws2_cards) == 1


def test_delete(vault, sample_card):
    """신분증 삭제"""
    vault.save(sample_card, workspace_id=1)
    result = vault.delete(sample_card.element_id)
    assert result is True
    assert vault.load(sample_card.element_id) is None


def test_delete_not_found(vault):
    """존재하지 않는 신분증 삭제"""
    result = vault.delete("nonexistent")
    assert result is False


def test_find_candidates_by_text(vault):
    """텍스트 유사도 기반 후보 탐색"""
    # "로그인" 버튼 신분증 (원본)
    ctx_original = ElementContext(tag_name="button", text_content="로그인")
    original = UIIdentityCard(
        element_id="original",
        selectors=SelectorSet(primary="#old-login"),
        context=ctx_original,
    )

    # "로그인" 텍스트를 가진 다른 버튼 (후보)
    ctx_candidate = ElementContext(tag_name="button", text_content="로그인")
    candidate = UIIdentityCard(
        element_id="candidate",
        selectors=SelectorSet(primary="#new-login"),
        context=ctx_candidate,
    )

    # 관련 없는 요소
    ctx_other = ElementContext(tag_name="div", text_content="장바구니")
    other = UIIdentityCard(
        element_id="other",
        selectors=SelectorSet(primary="#cart"),
        context=ctx_other,
    )

    vault.save(original, workspace_id=1)
    vault.save(candidate, workspace_id=1)
    vault.save(other, workspace_id=1)

    candidates = vault.find_candidates(original, workspace_id=1)

    # 후보가 발견되어야 함
    assert len(candidates) >= 1
    # 가장 유사한 후보가 첫 번째
    assert candidates[0]["selectors"] == "#new-login"
    # 관련 없는 요소는 포함되지 않거나 낮은 점수
    non_related = [c for c in candidates if c["selectors"] == "#cart"]
    assert len(non_related) == 0 or non_related[0]["similarity"] < candidates[0]["similarity"]


def test_record_heal(vault, sample_card):
    """치유 결과 기록 - old_id와 new card의 element_id가 달라야 함"""
    vault.save(sample_card, workspace_id=1)
    old_id = sample_card.element_id

    # 새로운 셀렉터로 새 신분증 생성 (element_id가 다름)
    new_ctx = ElementContext(
        parent_selector="form.login-form",
        text_content="로그인",
        tag_name="button",
    )
    new_id = generate_element_id("#healed-login-button", new_ctx)
    healed_card = UIIdentityCard(
        element_id=new_id,
        selectors=SelectorSet(primary="#healed-login-button"),
        context=new_ctx,
    )

    vault.record_heal(old_id, healed_card, workspace_id=1)

    # 기존 신분증 삭제 확인
    assert vault.load(old_id) is None

    # 치유된 신분증 존재 확인
    healed = vault.load(new_id)
    assert healed is not None
    assert healed.heal_count == 1
    assert healed.last_healed_at is not None


def test_similarity_score_same_text(vault):
    """동일 텍스트 - 높은 유사도"""
    ctx_a = ElementContext(tag_name="button", text_content="제출", parent_selector="form")
    ctx_b = ElementContext(tag_name="button", text_content="제출", parent_selector="form")

    card_a = UIIdentityCard("a", SelectorSet("#btn-a"), ctx_a)
    card_b = UIIdentityCard("b", SelectorSet("#btn-b"), ctx_b)

    score = vault._similarity_score(card_a, card_b)
    assert score >= 0.7  # tag + text + parent


def test_similarity_score_different(vault):
    """완전히 다른 요소 - 낮은 유사도"""
    ctx_a = ElementContext(tag_name="button", text_content="로그인")
    ctx_b = ElementContext(tag_name="input", text_content="이메일 입력")

    card_a = UIIdentityCard("a", SelectorSet("#btn"), ctx_a)
    card_b = UIIdentityCard("b", SelectorSet("#input"), ctx_b)

    score = vault._similarity_score(card_a, card_b)
    assert score < 0.3
