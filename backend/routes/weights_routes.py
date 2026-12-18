import copy

from flask import Blueprint, jsonify, g, request
from routes.auth import require_admin
from routes.dashboard import _parse_filters
from routes.analytics import pss10_correlation_stats
from extensions import db
from models.scoring_weight import ScoringWeight
from utils.audit import write_audit

weights_bp = Blueprint('weights', __name__)

_INDICATOR_SCHEMA = {
    'deadline': ['avoidance', 'sleep_sacrifice', 'anxiety_rt', 'social_withdrawal', 'dropout'],
    'sleep':    ['routine', 'sleep_quality', 'recovery', 'irritability'],
    'social':   ['withdrawal', 'support_rejection', 'catastrophising', 'resilience'],
}

_SCENARIO_LABELS = {
    'deadline': 'Assignment deadline',
    'sleep':    'Sleep decisions',
    'social':   'Social interaction',
}


def _weight_dict(v: ScoringWeight) -> dict:
    return {
        'id':               v.id,
        'versionLabel':     v.version_label,
        'isActive':         v.is_active,
        'pilotPearsonR':    v.pilot_pearson_r,
        'appliedAt':        v.applied_at.isoformat() if v.applied_at else None,
        'calibrationNote':  v.calibration_note,
        'indicatorWeights': v.indicator_weights,
        'wGameDeadline':    v.w_game_deadline,
        'wGameSleep':       v.w_game_sleep,
        'wGameSocial':      v.w_game_social,
        'rtThresholdLowMs':  v.rt_threshold_low_ms,
        'rtThresholdMidMs':  v.rt_threshold_mid_ms,
        'rtThresholdHighMs': v.rt_threshold_high_ms,
        'riskBandLowMax':   v.risk_band_low_max,
        'riskBandModMax':   v.risk_band_mod_max,
    }


def _validate_indicator_weights(iw) -> str | None:
    if not isinstance(iw, dict):
        return 'indicatorWeights must be an object'
    for scenario, keys in _INDICATOR_SCHEMA.items():
        if scenario not in iw:
            return f'Missing scenario: {scenario}'
        weights = iw[scenario]
        if not isinstance(weights, dict):
            return f'Invalid weights for {scenario}'
        for key in keys:
            if key not in weights:
                return f'Missing indicator {key} in {scenario}'
            val = weights[key]
            if not isinstance(val, (int, float)) or val < 0 or val > 1:
                return f'{key} must be between 0 and 1'
        total = sum(weights[k] for k in keys)
        if abs(total - 1.0) > 0.01:
            label = _SCENARIO_LABELS.get(scenario, scenario)
            return f'{label} weights must sum to 100% (got {round(total * 100, 1)}%)'
    return None


def _validate_scenario_weights(w_dl, w_sleep, w_social) -> str | None:
    for name, val in [('Deadline', w_dl), ('Sleep', w_sleep), ('Social', w_social)]:
        if not isinstance(val, (int, float)) or val < 0 or val > 1:
            return f'{name} scenario weight must be between 0 and 1'
    total = w_dl + w_sleep + w_social
    if abs(total - 1.0) > 0.01:
        return f'Scenario weights must sum to 100% (got {round(total * 100, 1)}%)'
    return None


def _validate_rt_thresholds(low, mid, high) -> str | None:
    for label, val in [('Low', low), ('Mid', mid), ('High', high)]:
        if not isinstance(val, int) or val < 0:
            return f'RT {label} threshold must be a positive integer (ms)'
    if not (low < mid < high):
        return 'RT thresholds must satisfy low < mid < high'
    return None


def _validate_risk_bands(low_max, mod_max) -> str | None:
    if not isinstance(low_max, (int, float)) or not isinstance(mod_max, (int, float)):
        return 'Risk band thresholds must be numbers'
    if not (0 < low_max < mod_max < 10):
        return 'Risk bands must satisfy 0 < low max < moderate max < 10'
    return None


def _parse_body(data: dict, source: ScoringWeight | None = None) -> tuple[dict | None, str | None]:
    """Parse and validate weight fields. Returns (fields, error)."""
    iw = data.get('indicatorWeights')
    if iw is None and source:
        iw = copy.deepcopy(source.indicator_weights)
    err = _validate_indicator_weights(iw)
    if err:
        return None, err

    w_dl    = data.get('wGameDeadline',    source.w_game_deadline  if source else 0.40)
    w_sleep = data.get('wGameSleep',       source.w_game_sleep     if source else 0.35)
    w_soc   = data.get('wGameSocial',      source.w_game_social    if source else 0.25)
    err = _validate_scenario_weights(w_dl, w_sleep, w_soc)
    if err:
        return None, err

    rt_low  = data.get('rtThresholdLowMs',  source.rt_threshold_low_ms  if source else 2000)
    rt_mid  = data.get('rtThresholdMidMs',  source.rt_threshold_mid_ms  if source else 4000)
    rt_high = data.get('rtThresholdHighMs', source.rt_threshold_high_ms if source else 7000)
    err = _validate_rt_thresholds(rt_low, rt_mid, rt_high)
    if err:
        return None, err

    rb_low = data.get('riskBandLowMax', source.risk_band_low_max if source else 3.5)
    rb_mod = data.get('riskBandModMax', source.risk_band_mod_max if source else 6.5)
    err = _validate_risk_bands(rb_low, rb_mod)
    if err:
        return None, err

    pilot_r = data.get('pilotPearsonR', source.pilot_pearson_r if source else None)
    if pilot_r is not None and pilot_r != '':
        if not isinstance(pilot_r, (int, float)) or pilot_r < -1 or pilot_r > 1:
            return None, 'pilotPearsonR must be between -1 and 1'

    note = data.get('calibrationNote', source.calibration_note if source else None)
    if note is not None and not isinstance(note, str):
        return None, 'calibrationNote must be a string'

    return {
        'indicator_weights':    iw,
        'w_game_deadline':      float(w_dl),
        'w_game_sleep':         float(w_sleep),
        'w_game_social':        float(w_soc),
        'rt_threshold_low_ms':  int(rt_low),
        'rt_threshold_mid_ms':  int(rt_mid),
        'rt_threshold_high_ms': int(rt_high),
        'risk_band_low_max':    float(rb_low),
        'risk_band_mod_max':    float(rb_mod),
        'pilot_pearson_r':      float(pilot_r) if pilot_r is not None and pilot_r != '' else None,
        'calibration_note':     note or None,
    }, None


def _default_source() -> ScoringWeight | None:
    return db.session.execute(
        db.select(ScoringWeight).filter_by(is_active=True)
    ).scalar_one_or_none() or db.session.execute(
        db.select(ScoringWeight).order_by(ScoringWeight.applied_at.desc())
    ).scalars().first()


@weights_bp.route('/weights', methods=['GET'])
@require_admin
def list_weights():
    versions = db.session.execute(
        db.select(ScoringWeight).order_by(ScoringWeight.applied_at.desc())
    ).scalars().all()
    return jsonify({'versions': [_weight_dict(v) for v in versions]})


@weights_bp.route('/weights/<version_id>', methods=['GET'])
@require_admin
def get_weight(version_id):
    version = db.get_or_404(ScoringWeight, version_id)
    return jsonify(_weight_dict(version))


@weights_bp.route('/weights', methods=['POST'])
@require_admin
def create_weight():
    data = request.get_json(silent=True) or {}
    label = (data.get('versionLabel') or '').strip()
    if not label:
        return jsonify({'error': 'versionLabel is required'}), 400
    if len(label) > 30:
        return jsonify({'error': 'versionLabel must be 30 characters or fewer'}), 400

    exists = db.session.execute(
        db.select(ScoringWeight).where(ScoringWeight.version_label == label)
    ).scalar_one_or_none()
    if exists:
        return jsonify({'error': f'Version "{label}" already exists'}), 409

    clone_id = data.get('cloneFromId')
    source = db.get_or_404(ScoringWeight, clone_id) if clone_id else _default_source()

    fields, err = _parse_body(data, source)
    if err:
        return jsonify({'error': err}), 400

    version = ScoringWeight(version_label=label, is_active=False, **fields)
    db.session.add(version)
    db.session.flush()

    write_audit(
        'WEIGHT_CREATED',
        entity_type='scoring_weight_versions',
        entity_id=version.id,
        performed_by=g.current_user,
        details={'versionLabel': label, 'clonedFrom': source.version_label if source else None},
    )
    db.session.commit()
    return jsonify(_weight_dict(version)), 201


@weights_bp.route('/weights/<version_id>', methods=['PUT', 'PATCH'])
@require_admin
def update_weight(version_id):
    version = db.get_or_404(ScoringWeight, version_id)
    data = request.get_json(silent=True) or {}

    new_label = data.get('versionLabel')
    if new_label is not None:
        new_label = new_label.strip()
        if not new_label:
            return jsonify({'error': 'versionLabel cannot be empty'}), 400
        if len(new_label) > 30:
            return jsonify({'error': 'versionLabel must be 30 characters or fewer'}), 400
        if new_label != version.version_label:
            clash = db.session.execute(
                db.select(ScoringWeight).where(ScoringWeight.version_label == new_label)
            ).scalar_one_or_none()
            if clash:
                return jsonify({'error': f'Version "{new_label}" already exists'}), 409
            version.version_label = new_label

    fields, err = _parse_body(data, version)
    if err:
        return jsonify({'error': err}), 400

    for key, val in fields.items():
        setattr(version, key, val)

    write_audit(
        'WEIGHT_UPDATED',
        entity_type='scoring_weight_versions',
        entity_id=version_id,
        performed_by=g.current_user,
        details={'versionLabel': version.version_label},
    )
    db.session.commit()
    return jsonify(_weight_dict(version))


@weights_bp.route('/weights/<version_id>', methods=['DELETE'])
@require_admin
def delete_weight(version_id):
    version = db.get_or_404(ScoringWeight, version_id)
    if version.is_active:
        return jsonify({'error': 'Cannot delete the active weight version'}), 400

    label = version.version_label
    db.session.delete(version)
    write_audit(
        'WEIGHT_DELETED',
        entity_type='scoring_weight_versions',
        entity_id=version_id,
        performed_by=g.current_user,
        details={'versionLabel': label},
    )
    db.session.commit()
    return jsonify({'success': True})


def _activate(version_id: str):
    db.session.execute(db.update(ScoringWeight).values(is_active=False))
    version = db.get_or_404(ScoringWeight, version_id)
    version.is_active = True

    write_audit(
        'WEIGHT_CHANGE',
        entity_type='scoring_weight_versions',
        entity_id=version_id,
        performed_by=g.current_user,
        details={'activatedVersion': version.version_label},
    )
    db.session.commit()
    return jsonify({'success': True})


@weights_bp.route('/weights/<version_id>/record-pilot-r', methods=['PATCH'])
@require_admin
def record_pilot_r(version_id):
    """Save current PSS-10 Pearson r (full-semester, all games) onto a weight version."""
    version = db.get_or_404(ScoringWeight, version_id)
    game, period, selected_weeks = _parse_filters()
    stats = pss10_correlation_stats(game, period, selected_weeks)

    if stats['pearsonR'] is None:
        return jsonify({
            'error': (
                f'Cannot record Pearson r: need at least 2 paired sessions '
                f'(n={stats["n"]}). Check PSS-10 Correlation page.'
            ),
        }), 400

    version.pilot_pearson_r = stats['pearsonR']
    write_audit(
        'WEIGHT_PILOT_R_RECORDED',
        entity_type='scoring_weight_versions',
        entity_id=version_id,
        performed_by=g.current_user,
        details={
            'versionLabel': version.version_label,
            'pearsonR':     stats['pearsonR'],
            'spearmanRho':  stats['spearmanRho'],
            'n':            stats['n'],
            'filter':       {'game': game, 'period': period, 'weeks': selected_weeks},
        },
    )
    db.session.commit()
    return jsonify({
        **_weight_dict(version),
        'recordedPearsonR':    stats['pearsonR'],
        'recordedSpearmanRho': stats['spearmanRho'],
        'recordedN':           stats['n'],
    })


@weights_bp.route('/weights/<version_id>/activate', methods=['PATCH', 'PUT'])
@require_admin
def activate_weight(version_id):
    return _activate(version_id)
