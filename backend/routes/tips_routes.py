from flask import Blueprint, request, jsonify, g
from sqlalchemy import func
from routes.auth import require_admin
from extensions import db
from models.wellbeing_tip import WellbeingTip
from data.tips_defaults import VALID_SCENARIOS
from data.tips_metadata import SCENARIO_INDICATORS
from services.tip_validation import parse_tip_fields
from models.game_session import GameSession
from models.wellbeing_score import WellbeingScore
from services.tips import list_active_tips, list_archived_tips, tip_dict
from services.playthrough import sessions_for_playthrough
from routes.sessions import player_forbidden
from services.tip_personalization import (
    indicators_for_session, personalize_playthrough, personalize_tips,
)
from utils.audit import write_audit

tips_bp = Blueprint('tips', __name__)


def _optional_text(item, key: str):
    if not isinstance(item, dict):
        return None
    return (item.get(key) or '').strip() or None


def _validate_scenario(scenario_id: str):
    if scenario_id not in VALID_SCENARIOS:
        return jsonify({'error': f'Unknown scenario: {scenario_id}'}), 404
    return None


@tips_bp.route('/tips/personalized', methods=['GET'])
def get_tips_personalized():
    """Tips matched to the highest indicators (single session or full journey)."""
    playthrough_id = request.args.get('playthroughId', '').strip()
    session_id = request.args.get('sessionId', '').strip()

    if playthrough_id:
        sessions = sessions_for_playthrough(playthrough_id)
        if not sessions:
            return jsonify({'error': 'Playthrough not found'}), 404
        denied = player_forbidden(sessions[0])
        if denied:
            return denied
        if len(sessions) < 3:
            return jsonify({'error': 'Full journey not complete yet'}), 400

        last = sessions[-1]
        wellbeing = last.wellbeing_score
        if not wellbeing:
            return jsonify({'error': 'Journey has no wellbeing score yet'}), 404

        result = personalize_playthrough(playthrough_id)
        return jsonify({
            'scenarioId':           last.scenario_id,
            'playthroughId':        playthrough_id,
            'riskBand':             wellbeing.risk_band,
            'compositeIndex':       wellbeing.composite_index,
            'playthroughComposite': wellbeing.playthrough_composite,
            'personalized':         True,
            **result,
        })

    if not session_id:
        return jsonify({'error': 'sessionId or playthroughId is required'}), 400

    session = db.session.get(GameSession, session_id)
    if not session:
        return jsonify({'error': 'Session not found'}), 404
    denied = player_forbidden(session)
    if denied:
        return denied

    err = _validate_scenario(session.scenario_id)
    if err:
        return err

    wellbeing = db.session.execute(
        db.select(WellbeingScore).filter_by(session_id=session_id)
    ).scalar_one_or_none()
    if not wellbeing:
        return jsonify({'error': 'Session has no wellbeing score yet'}), 404

    ind_scores = indicators_for_session(session.scenario_id, wellbeing)
    result = personalize_tips(session.scenario_id, ind_scores)
    return jsonify({
        'scenarioId':      session.scenario_id,
        'riskBand':        wellbeing.risk_band,
        'compositeIndex':  wellbeing.composite_index,
        'personalized':    True,
        **result,
    })


@tips_bp.route('/tips/<scenario_id>/public', methods=['GET'])
def get_tips_public(scenario_id):
    """Generic tips for a scenario (fallback when no sessionId)."""
    err = _validate_scenario(scenario_id)
    if err:
        return err
    tips = list_active_tips(scenario_id)
    return jsonify({
        'scenarioId': scenario_id,
        'tips': [t['tipText'] for t in tips],
        'personalized': False,
    })


@tips_bp.route('/tips/metadata', methods=['GET'])
@require_admin
def get_tips_metadata():
    return jsonify({
        'scenarios': VALID_SCENARIOS,
        'indicatorsByScenario': SCENARIO_INDICATORS,
    })


@tips_bp.route('/tips/<scenario_id>/archived', methods=['GET'])
@require_admin
def get_archived_tips(scenario_id):
    err = _validate_scenario(scenario_id)
    if err:
        return err
    rows = list_archived_tips(scenario_id)
    return jsonify({
        'scenarioId': scenario_id,
        'rows': rows,
        'count': len(rows),
    })


@tips_bp.route('/tips/<scenario_id>', methods=['GET'])
@require_admin
def get_tips(scenario_id):
    err = _validate_scenario(scenario_id)
    if err:
        return err
    rows = list_active_tips(scenario_id)
    return jsonify({
        'scenarioId': scenario_id,
        'tips': [t['tipText'] for t in rows],
        'rows': rows,
    })


@tips_bp.route('/tips/<scenario_id>', methods=['POST'])
@require_admin
def create_tip(scenario_id):
    err = _validate_scenario(scenario_id)
    if err:
        return err

    data = request.get_json(silent=True) or {}
    text = (data.get('tipText') or '').strip()
    if not text:
        return jsonify({'error': 'tipText is required'}), 400

    indicator, pss_items, err = parse_tip_fields(scenario_id, data)
    if err:
        return jsonify({'error': err}), 400

    max_order = db.session.execute(
        db.select(func.max(WellbeingTip.tip_order))
        .where(WellbeingTip.scenario_id == scenario_id)
        .where(WellbeingTip.is_active.is_(True))
    ).scalar() or 0

    tip = WellbeingTip(
        scenario_id=scenario_id,
        tip_order=data.get('tipOrder') or (max_order + 1),
        tip_title=(data.get('tipTitle') or '').strip() or None,
        tip_text=text,
        tip_actions=(data.get('tipActions') or '').strip() or None,
        reference_name=(data.get('referenceName') or '').strip() or None,
        reference_url=(data.get('referenceUrl') or '').strip() or None,
        pss_items=pss_items,
        indicator=indicator,
        is_active=True,
    )
    db.session.add(tip)
    write_audit('TIP_CREATED', entity_type='wellbeing_tips', entity_id=tip.id,
                performed_by=g.current_user, details={'scenario': scenario_id})
    db.session.commit()
    return jsonify(tip_dict(tip)), 201


@tips_bp.route('/tips/item/<tip_id>', methods=['PATCH', 'PUT'])
@require_admin
def update_tip(tip_id):
    tip = db.get_or_404(WellbeingTip, tip_id)
    data = request.get_json(silent=True) or {}

    if 'tipText' in data:
        text = (data['tipText'] or '').strip()
        if not text:
            return jsonify({'error': 'tipText cannot be empty'}), 400
        tip.tip_text = text
    for key, column in (
        ('tipTitle', 'tip_title'),
        ('tipActions', 'tip_actions'),
        ('referenceName', 'reference_name'),
        ('referenceUrl', 'reference_url'),
    ):
        if key in data:
            setattr(tip, column, (data.get(key) or '').strip() or None)
    if 'tipOrder' in data:
        tip.tip_order = int(data['tipOrder'])

    if 'pssItems' in data or 'indicator' in data:
        patch = {
            'indicator': data.get('indicator') if 'indicator' in data else tip.indicator,
            'pssItems':  data.get('pssItems')  if 'pssItems' in data else tip.pss_items,
        }
        indicator, pss_items, err = parse_tip_fields(tip.scenario_id, patch)
        if err:
            return jsonify({'error': err}), 400
        tip.indicator = indicator
        tip.pss_items = pss_items

    write_audit('TIP_UPDATED', entity_type='wellbeing_tips', entity_id=tip_id,
                performed_by=g.current_user, details={'scenario': tip.scenario_id})
    db.session.commit()
    return jsonify(tip_dict(tip))


@tips_bp.route('/tips/item/<tip_id>/restore', methods=['POST'])
@require_admin
def restore_tip(tip_id):
    tip = db.get_or_404(WellbeingTip, tip_id)
    if tip.is_active:
        return jsonify({'error': 'Tip is already active'}), 400

    max_order = db.session.execute(
        db.select(func.max(WellbeingTip.tip_order))
        .where(WellbeingTip.scenario_id == tip.scenario_id)
        .where(WellbeingTip.is_active.is_(True))
    ).scalar() or 0

    tip.is_active = True
    tip.tip_order = max_order + 1
    write_audit('TIP_RESTORED', entity_type='wellbeing_tips', entity_id=tip_id,
                performed_by=g.current_user, details={'scenario': tip.scenario_id})
    db.session.commit()
    return jsonify(tip_dict(tip))


@tips_bp.route('/tips/item/<tip_id>', methods=['DELETE'])
@require_admin
def delete_tip(tip_id):
    """Soft-delete: sets is_active=false; row remains in wellbeing_tips."""
    tip = db.get_or_404(WellbeingTip, tip_id)
    tip.is_active = False
    write_audit('TIP_ARCHIVED', entity_type='wellbeing_tips', entity_id=tip_id,
                performed_by=g.current_user, details={'scenario': tip.scenario_id})
    db.session.commit()
    return jsonify({
        'success': True,
        'archived': True,
        'message': 'Tip archived — hidden from students but kept in the database.',
    })


@tips_bp.route('/tips/<scenario_id>', methods=['PUT'])
@require_admin
def replace_tips(scenario_id):
    """Bulk save from dashboard — upsert by id, deactivate removed tips."""
    err = _validate_scenario(scenario_id)
    if err:
        return err

    payload = request.get_json(silent=True) or {}
    raw_rows = payload.get('rows')
    raw_strings = payload.get('tips', [])

    if raw_rows is None:
        raw_rows = [
            {'tipText': s, 'tipOrder': i + 1}
            for i, s in enumerate(raw_strings)
            if isinstance(s, str) and s.strip()
        ]

    existing_by_id = {
        t.id: t
        for t in db.session.execute(
            db.select(WellbeingTip).where(WellbeingTip.scenario_id == scenario_id)
        ).scalars().all()
    }

    prepared = []
    for i, item in enumerate(raw_rows):
        if isinstance(item, str):
            text = item.strip()
            order = i + 1
            tip_id = None
            fields = {'indicator': None, 'pssItems': None}
            extras = {}
        else:
            text = (item.get('tipText') or '').strip()
            order = item.get('tipOrder') or (i + 1)
            tip_id = item.get('id')
            fields = {
                'indicator': item.get('indicator'),
                'pssItems':  item.get('pssItems'),
            }
            extras = item
        if not text:
            continue

        indicator, pss_items, err = parse_tip_fields(scenario_id, fields)
        if err:
            return jsonify({'error': err}), 400
        prepared.append((tip_id, order, text, indicator, pss_items, extras))

    # Hide every current tip, then move its order number out of the way.
    # A database can keep that number unique even after the tip is hidden.
    for tip in existing_by_id.values():
        tip.is_active = False
    db.session.flush()
    orders = [tip.tip_order for tip in existing_by_id.values()]
    slot = (min(orders) if orders else 0) - 1
    for tip in existing_by_id.values():
        tip.tip_order = slot
        slot -= 1
    db.session.flush()

    for tip_id, order, text, indicator, pss_items, extras in prepared:
        if tip_id and tip_id in existing_by_id:
            tip = existing_by_id[tip_id]
            tip.tip_text = text
            tip.tip_order = order
            tip.is_active = True
            tip.indicator = indicator
            tip.pss_items = pss_items
            tip.tip_title = _optional_text(extras, 'tipTitle')
            tip.tip_actions = _optional_text(extras, 'tipActions')
            tip.reference_name = _optional_text(extras, 'referenceName')
            tip.reference_url = _optional_text(extras, 'referenceUrl')
        else:
            db.session.add(WellbeingTip(
                scenario_id=scenario_id,
                tip_order=order,
                tip_title=_optional_text(extras, 'tipTitle'),
                tip_text=text,
                tip_actions=_optional_text(extras, 'tipActions'),
                reference_name=_optional_text(extras, 'referenceName'),
                reference_url=_optional_text(extras, 'referenceUrl'),
                pss_items=pss_items,
                indicator=indicator,
                is_active=True,
            ))

    write_audit(
        'TIPS_UPDATED',
        entity_type='wellbeing_tips',
        entity_id=scenario_id,
        performed_by=g.current_user,
        details={'scenario': scenario_id, 'count': len(raw_rows)},
    )
    db.session.commit()

    rows = list_active_tips(scenario_id)
    return jsonify({
        'success': True,
        'tips': [r['tipText'] for r in rows],
        'rows': rows,
    })
