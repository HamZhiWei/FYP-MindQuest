import math
from flask import Blueprint, jsonify
from routes.auth import require_admin
from routes.dashboard import _game_filter, _period_filter, _parse_filters
from extensions import db
from models import GameSession, WellbeingScore, PSS10Response, ScoringWeight

analytics_bp = Blueprint('analytics', __name__)


def _pearson_r(xs, ys):
    n = len(xs)
    if n < 2:
        return None
    mx, my = sum(xs) / n, sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx  = math.sqrt(sum((x - mx) ** 2 for x in xs))
    dy  = math.sqrt(sum((y - my) ** 2 for y in ys))
    return round(num / (dx * dy), 3) if dx and dy else None


def _spearman_rho(xs, ys):
    n = len(xs)
    if n < 2:
        return None

    def ranks(lst):
        order = sorted(range(n), key=lambda i: lst[i])
        r = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j + 1 < n and lst[order[j + 1]] == lst[order[i]]:
                j += 1
            avg = (i + j + 2) / 2
            for k in range(i, j + 1):
                r[order[k]] = avg
            i = j + 1
        return r

    rx, ry = ranks(xs), ranks(ys)
    d_sq = sum((rx[i] - ry[i]) ** 2 for i in range(n))
    denom = n * (n ** 2 - 1)
    return round(1 - 6 * d_sq / denom, 3) if denom else None


def _active_weight_info():
    active = db.session.execute(
        db.select(ScoringWeight).filter_by(is_active=True)
    ).scalar_one_or_none()
    if not active:
        return {'activeWeightVersion': None, 'activeWeightPilotR': None}
    return {
        'activeWeightVersion': active.version_label,
        'activeWeightPilotR':  active.pilot_pearson_r,
    }


def _wellbeing_y(ws: WellbeingScore) -> float:
    """Use cross-scenario composite when a full journey was completed."""
    if ws.playthrough_composite is not None:
        return ws.playthrough_composite
    return ws.composite_index


def _pss10_correlation_rows(game: str, period: str, selected_weeks):
    return db.session.execute(
        db.select(WellbeingScore, PSS10Response)
        .join(PSS10Response, PSS10Response.session_id == WellbeingScore.session_id)
        .join(GameSession, GameSession.id == WellbeingScore.session_id)
        .where(_game_filter(game))
        .where(_period_filter(period, selected_weeks))
        .where(GameSession.flagged_as_invalid.is_(False))
    ).all()


def _indicator_r(scenario_id: str, attr: str, game: str, period: str, selected_weeks):
    """Correlate one indicator with the stress form from the story that records it."""
    if game and game != 'all' and game != scenario_id:
        return None
    rows = db.session.execute(
        db.select(getattr(WellbeingScore, attr), PSS10Response.total_score)
        .join(GameSession, GameSession.id == WellbeingScore.session_id)
        .join(PSS10Response, PSS10Response.playthrough_id == GameSession.playthrough_id)
        .where(GameSession.scenario_id == scenario_id)
        .where(GameSession.flagged_as_invalid.is_(False))
        .where(GameSession.playthrough_id.isnot(None))
        .where(_period_filter(period, selected_weeks))
    ).all()
    if len(rows) < 2:
        return None
    return _pearson_r([score for score, _pss in rows], [pss for _score, pss in rows])


def pss10_correlation_stats(game: str = 'all', period: str = 'full', selected_weeks=None) -> dict:
    """Core PSS-10 correlation metrics (shared by dashboard and weight recording)."""
    rows = _pss10_correlation_rows(game, period, selected_weeks)
    if not rows:
        return {
            'n': 0, 'pearsonR': None, 'spearmanRho': None,
            'weightVersionsInData': [],
        }

    composites = [_wellbeing_y(ws) for ws, _ in rows]
    pss10s     = [pr.total_score for _, pr in rows]
    return {
        'n':                    len(rows),
        'pearsonR':             _pearson_r(composites, pss10s),
        'spearmanRho':          _spearman_rho(composites, pss10s),
        'weightVersionsInData': sorted({ws.weight_version for ws, _ in rows if ws.weight_version}),
    }


@analytics_bp.route('/pss10-correlation', methods=['GET'])
@require_admin
def pss10_correlation():
    game, period, selected_weeks = _parse_filters()
    rows = _pss10_correlation_rows(game, period, selected_weeks)
    weight_info = _active_weight_info()

    if not rows:
        return jsonify({
            'n': 0, 'pearsonR': None, 'spearmanRho': None,
            'dataPoints': [], 'perIndicator': [], 'bandDistribution': {},
            **weight_info,
        })

    composites = [_wellbeing_y(ws) for ws, _ in rows]
    pss10s     = [pr.total_score for _, pr in rows]

    # Irritability is always stored as 0. The others come from the story that records them.
    per_indicator = [
        {'name': 'Avoidance', 'r': _indicator_r(
            'assignment-deadline', 'avoidance_score', game, period, selected_weeks)},
        {'name': 'Sleep Sacrifice', 'r': _indicator_r(
            'assignment-deadline', 'sleep_sacrifice_score', game, period, selected_weeks)},
        {'name': 'Anxiety (RT)', 'r': _indicator_r(
            'assignment-deadline', 'anxiety_proxy_score', game, period, selected_weeks)},
        {'name': 'Social Withdrawal', 'r': _indicator_r(
            'assignment-deadline', 'social_withdrawal_score', game, period, selected_weeks)},
        {'name': 'Irritability', 'r': None},
        {'name': 'Catastrophising', 'r': _indicator_r(
            'social-interaction', 'catastrophising_score', game, period, selected_weeks)},
        {'name': 'Resilience Failure', 'r': _indicator_r(
            'social-interaction', 'resilience_failure_score', game, period, selected_weeks)},
    ]

    band_dist: dict[str, int] = {}
    for _, pr in rows:
        band_dist[pr.stress_band] = band_dist.get(pr.stress_band, 0) + 1

    stats = pss10_correlation_stats(game, period, selected_weeks)

    return jsonify({
        'dataPoints':       [{'composite': c, 'pss10Total': p} for c, p in zip(composites, pss10s)],
        'perIndicator':     per_indicator,
        'bandDistribution': band_dist,
        **stats,
        **weight_info,
    })
