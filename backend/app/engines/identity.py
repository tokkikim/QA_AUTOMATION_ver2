"""
UI Identity Card Engine
Phase 0: 요소 지문 생성 및 유사도 기반 재탐색 (Assisted Self-Healing 기반)
"""
import hashlib
import json
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional, List, Dict, Any
from pathlib import Path
import sqlite3


@dataclass
class SelectorSet:
    """요소를 찾기 위한 셀렉터 집합"""
    primary: str
    fallback: List[str] = field(default_factory=list)


@dataclass
class ElementContext:
    """요소의 주변 맥락 정보"""
    parent_selector: Optional[str] = None
    text_content: Optional[str] = None
    tag_name: Optional[str] = None
    position: Optional[Dict[str, float]] = None
    aria_label: Optional[str] = None
    data_testid: Optional[str] = None


@dataclass
class UIIdentityCard:
    """
    UI 요소의 신분증

    요소를 고유하게 식별하는 다중 지표를 저장합니다.
    UI가 변경되어도 유사도 분석으로 요소를 재탐색할 수 있도록 설계되었습니다.
    """
    element_id: str              # 고유 식별자 (자동 생성)
    selectors: SelectorSet       # 셀렉터 집합
    context: ElementContext      # 주변 맥락
    visual_fingerprint: Optional[str] = None  # 비주얼 해시 (Phase 1)
    confidence_score: float = 1.0  # 신뢰도 점수 (0.0 ~ 1.0)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    heal_count: int = 0         # 자가 치유 횟수
    last_healed_at: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UIIdentityCard":
        data["selectors"] = SelectorSet(**data["selectors"])
        data["context"] = ElementContext(**data["context"])
        return cls(**data)


def generate_element_id(primary_selector: str, context: ElementContext) -> str:
    """요소 고유 ID 생성 (셀렉터 + 맥락 해시)"""
    raw = f"{primary_selector}|{context.parent_selector}|{context.text_content}|{context.tag_name}"
    return hashlib.md5(raw.encode()).hexdigest()[:12]


class IdentityVault:
    """
    UI 신분증 저장소

    로컬 SQLite에 신분증을 저장하고, 유사도 기반 재탐색을 지원합니다.

    Phase 0: 기본 CRUD
    Phase 1: 유사도 분석 + Assisted Healing 인터페이스
    """

    def __init__(self, db_path: str = "./veriflow_identity.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self) -> None:
        """DB 초기화"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS identity_cards (
                    element_id      TEXT PRIMARY KEY,
                    workspace_id    INTEGER NOT NULL,
                    scenario_id     INTEGER,
                    data            TEXT NOT NULL,
                    confidence      REAL DEFAULT 1.0,
                    heal_count      INTEGER DEFAULT 0,
                    created_at      TEXT NOT NULL,
                    updated_at      TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_workspace
                ON identity_cards(workspace_id)
            """)
            conn.commit()

    def save(self, card: UIIdentityCard, workspace_id: int, scenario_id: int = None) -> None:
        """신분증 저장 (없으면 생성, 있으면 업데이트)"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO identity_cards
                    (element_id, workspace_id, scenario_id, data, confidence, heal_count, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(element_id) DO UPDATE SET
                    data       = excluded.data,
                    confidence = excluded.confidence,
                    heal_count = excluded.heal_count,
                    updated_at = excluded.updated_at
            """, (
                card.element_id,
                workspace_id,
                scenario_id,
                json.dumps(card.to_dict()),
                card.confidence_score,
                card.heal_count,
                card.created_at,
                card.updated_at,
            ))
            conn.commit()

    def load(self, element_id: str) -> Optional[UIIdentityCard]:
        """신분증 단건 조회"""
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT data FROM identity_cards WHERE element_id = ?",
                (element_id,)
            ).fetchone()

        if not row:
            return None
        return UIIdentityCard.from_dict(json.loads(row[0]))

    def load_by_workspace(self, workspace_id: int) -> List[UIIdentityCard]:
        """워크스페이스별 신분증 목록 조회"""
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                "SELECT data FROM identity_cards WHERE workspace_id = ? ORDER BY updated_at DESC",
                (workspace_id,)
            ).fetchall()

        return [UIIdentityCard.from_dict(json.loads(r[0])) for r in rows]

    def delete(self, element_id: str) -> bool:
        """신분증 삭제"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                "DELETE FROM identity_cards WHERE element_id = ?",
                (element_id,)
            )
            conn.commit()
            return cursor.rowcount > 0

    def find_candidates(
        self,
        failed_card: UIIdentityCard,
        workspace_id: int,
        top_k: int = 5,
    ) -> List[Dict[str, Any]]:
        """
        유사도 기반 후보 요소 탐색 (Assisted Healing 핵심)

        실패한 신분증과 유사한 신분증을 찾아 후보 목록을 반환합니다.
        사용자가 후보 중 올바른 요소를 선택하면, 신분증을 업데이트합니다.

        Args:
            failed_card: 탐색에 실패한 요소의 신분증
            workspace_id: 같은 워크스페이스 내에서 탐색
            top_k: 반환할 최대 후보 수

        Returns:
            유사도 점수와 함께 정렬된 후보 목록
        """
        all_cards = self.load_by_workspace(workspace_id)
        candidates = []

        for card in all_cards:
            if card.element_id == failed_card.element_id:
                continue

            score = self._similarity_score(failed_card, card)
            if score > 0.3:  # 최소 유사도 임계값
                candidates.append({
                    "card": card,
                    "similarity": round(score, 3),
                    "selectors": card.selectors.primary,
                    "context_text": card.context.text_content,
                })

        # 유사도 내림차순 정렬
        candidates.sort(key=lambda x: x["similarity"], reverse=True)
        return candidates[:top_k]

    def record_heal(self, old_id: str, new_card: UIIdentityCard, workspace_id: int) -> None:
        """
        치유 결과 기록

        사용자가 올바른 요소를 선택한 후, 신분증을 업데이트합니다.
        """
        now = datetime.now().isoformat()
        new_card.heal_count += 1
        new_card.last_healed_at = now
        new_card.updated_at = now
        new_card.confidence_score = max(0.7, new_card.confidence_score - 0.1)

        # 기존 실패 신분증 삭제 후 새로운 신분증 저장
        self.delete(old_id)
        self.save(new_card, workspace_id)

    def _similarity_score(self, a: UIIdentityCard, b: UIIdentityCard) -> float:
        """
        두 신분증 간 유사도 계산 (0.0 ~ 1.0)

        가중치 기반 점수:
        - tag_name 일치: 30%
        - text_content 유사도: 40%
        - parent_selector 일치: 20%
        - aria_label 일치: 10%
        """
        score = 0.0

        # tag_name 일치 (30%)
        if (a.context.tag_name and b.context.tag_name
                and a.context.tag_name == b.context.tag_name):
            score += 0.30

        # text_content 유사도 (40%)
        if a.context.text_content and b.context.text_content:
            ta, tb = a.context.text_content.lower(), b.context.text_content.lower()
            if ta == tb:
                score += 0.40
            elif ta in tb or tb in ta:
                score += 0.20

        # parent_selector 일치 (20%)
        if (a.context.parent_selector and b.context.parent_selector
                and a.context.parent_selector == b.context.parent_selector):
            score += 0.20

        # aria_label 일치 (10%)
        if (a.context.aria_label and b.context.aria_label
                and a.context.aria_label == b.context.aria_label):
            score += 0.10

        return score


# ============================================================================
# 팩토리 함수 - Playwright에서 요소 정보 추출 후 신분증 생성
# ============================================================================

async def capture_identity(page, selector: str) -> Optional[UIIdentityCard]:
    """
    Playwright Page에서 요소 정보를 추출하여 신분증 생성

    Args:
        page: Playwright Page 인스턴스
        selector: CSS/XPath 셀렉터

    Returns:
        생성된 UIIdentityCard 또는 None (요소를 찾지 못한 경우)
    """
    try:
        element = await page.wait_for_selector(selector, timeout=5000)
        if not element:
            return None

        # 요소 속성 추출
        tag_name = await element.evaluate("el => el.tagName.toLowerCase()")
        text_content = (await element.text_content() or "").strip()[:100]
        aria_label = await element.get_attribute("aria-label")
        data_testid = await element.get_attribute("data-testid")

        # 부모 정보
        parent_tag = await element.evaluate(
            "el => el.parentElement ? el.parentElement.tagName.toLowerCase() : null"
        )

        # fallback 셀렉터 생성
        fallback = []
        if data_testid:
            fallback.append(f"[data-testid='{data_testid}']")
        if aria_label:
            fallback.append(f"[aria-label='{aria_label}']")
        if text_content:
            fallback.append(f"{tag_name}:has-text('{text_content[:30]}')")

        context = ElementContext(
            parent_selector=f"{parent_tag}" if parent_tag else None,
            text_content=text_content or None,
            tag_name=tag_name,
            aria_label=aria_label,
            data_testid=data_testid,
        )

        element_id = generate_element_id(selector, context)

        return UIIdentityCard(
            element_id=element_id,
            selectors=SelectorSet(primary=selector, fallback=fallback),
            context=context,
            confidence_score=1.0,
        )

    except Exception as e:
        print(f"⚠️ Failed to capture identity for '{selector}': {e}")
        return None
