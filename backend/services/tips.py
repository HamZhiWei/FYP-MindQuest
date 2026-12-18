from data.tips_defaults import LONG_TIP_TEXT, RETIRED_TIP_TEXT, TIPS_SEED, VALID_SCENARIOS
from data.tips_metadata import SCENARIO_INDICATORS
from extensions import db
from models.wellbeing_tip import WellbeingTip


def indicator_label(scenario_id: str, indicator: str | None) -> str:
    if not indicator:
        return ''
    for item in SCENARIO_INDICATORS.get(scenario_id, []):
        if item['key'] == indicator:
            return item['label']
    return indicator.replace('_', ' ')


def tip_dict(t: WellbeingTip) -> dict:
    return {
        'id':             t.id,
        'tipOrder':       t.tip_order,
        'tipTitle':       t.tip_title,
        'tipText':        t.tip_text,
        'tipActions':     t.tip_actions,
        'referenceName':  t.reference_name,
        'referenceUrl':   t.reference_url,
        'pssItems':       t.pss_items,
        'indicator':      t.indicator,
        'indicatorLabel': indicator_label(t.scenario_id, t.indicator),
        'isActive':       t.is_active,
        'updatedAt':      t.updated_at.isoformat() if t.updated_at else None,
    }


def list_active_tips(scenario_id: str) -> list[dict]:
    if scenario_id not in VALID_SCENARIOS:
        return []

    rows = db.session.execute(
        db.select(WellbeingTip)
        .filter_by(scenario_id=scenario_id, is_active=True)
        .order_by(WellbeingTip.tip_order)
    ).scalars().all()
    return [tip_dict(r) for r in rows]


def align_shipped_tips() -> int:
    """Archive leftover shipped sentences and insert any missing evidence-based tips."""
    changed = 0
    active = db.session.execute(
        db.select(WellbeingTip).where(WellbeingTip.is_active.is_(True))
    ).scalars().all()
    for tip in active:
        if tip.tip_text in RETIRED_TIP_TEXT:
            tip.is_active = False
            changed += 1
    db.session.flush()

    active = db.session.execute(
        db.select(WellbeingTip).where(WellbeingTip.is_active.is_(True))
    ).scalars().all()
    have = {(t.scenario_id, t.indicator, (t.tip_title or '').strip()) for t in active}
    archived_rows = db.session.execute(
        db.select(WellbeingTip).where(WellbeingTip.is_active.is_(False))
    ).scalars().all()
    archived = {
        (t.scenario_id, t.indicator, (t.tip_title or '').strip())
        for t in archived_rows
    }
    # A renamed suggestion keeps its new title after it is removed.
    removed_current = {
        (t.scenario_id, t.indicator)
        for t in archived_rows
        if t.tip_text not in RETIRED_TIP_TEXT
    }
    # Archived rows can still hold an order on databases that unique the whole table.
    taken: dict[str, set[int]] = {}
    for scenario_id, tip_order in db.session.execute(
        db.select(WellbeingTip.scenario_id, WellbeingTip.tip_order)
    ):
        taken.setdefault(scenario_id, set()).add(tip_order)

    for scenario_id, order, title, text, actions, ref_name, ref_url, indicator in TIPS_SEED:
        if (scenario_id, indicator, title) in have:
            match = next(
                tip for tip in active
                if tip.scenario_id == scenario_id
                and tip.indicator == indicator
                and (tip.tip_title or '').strip() == title
            )
            if match.tip_text in LONG_TIP_TEXT:
                match.tip_text = text
                match.tip_actions = actions
                changed += 1
            continue
        if (scenario_id, indicator, title) in archived:
            continue
        if any(tip.scenario_id == scenario_id and tip.indicator == indicator for tip in active):
            continue
        if (scenario_id, indicator) in removed_current:
            continue
        used = taken.setdefault(scenario_id, set())
        slot = order
        while slot in used:
            slot += 1
        used.add(slot)
        db.session.add(WellbeingTip(
            scenario_id=scenario_id,
            tip_order=slot,
            tip_title=title,
            tip_text=text,
            tip_actions=actions,
            reference_name=ref_name,
            reference_url=ref_url,
            indicator=indicator,
            pss_items=None,
            is_active=True,
        ))
        have.add((scenario_id, indicator, title))
        changed += 1

    if changed:
        db.session.commit()
    return changed


def archive_retired_indicator_tips() -> int:
    """Response time and dropout are no longer tip scores."""
    rows = db.session.execute(
        db.select(WellbeingTip).where(
            WellbeingTip.is_active.is_(True),
            WellbeingTip.indicator.in_(('anxiety_rt', 'dropout')),
        )
    ).scalars().all()
    for tip in rows:
        tip.is_active = False
    if rows:
        db.session.commit()
    return len(rows)


def clear_pss_mapping() -> int:
    """Tips follow the indicator only. Drop any stored PSS question tags."""
    rows = db.session.execute(
        db.select(WellbeingTip).where(WellbeingTip.pss_items.isnot(None))
    ).scalars().all()
    for tip in rows:
        tip.pss_items = None
    if rows:
        db.session.commit()
    return len(rows)


def list_archived_tips(scenario_id: str) -> list[dict]:
    if scenario_id not in VALID_SCENARIOS:
        return []

    rows = db.session.execute(
        db.select(WellbeingTip)
        .filter_by(scenario_id=scenario_id, is_active=False)
        .order_by(WellbeingTip.updated_at.desc())
    ).scalars().all()
    return [tip_dict(r) for r in rows]
