"""Wellbeing scoring for storyline-v2 / choice-registry-v2."""

from __future__ import annotations

import re

from extensions import db
from models.game_session import GameSession
from models.wellbeing_score import WellbeingScore
from models.scoring_weight import ScoringWeight
from data.choice_registry_v2 import (
    CHOICE_REGISTRY,
    LIKERT_SCORE,
    MAX_RAW,
    REGISTRY_VERSION,
    SOCIAL_NODE_INDICATOR,
)

CLOCK_RE = re.compile(r'^(BED|WAKE)_(\d{2}):(\d{2})$')


def _hours_asleep(bed_hour: int, bed_minute: int, wake_hour: int, wake_minute: int) -> float:
    minutes = (wake_hour * 60 + wake_minute) - (bed_hour * 60 + bed_minute)
    if minutes <= 0:
        minutes += 24 * 60
    return minutes / 60


def _hours_score(hours: float) -> float:
    """0 inside 7–9 hours, 1 for the borderline bands, 2 outside 6–11."""
    if 7 <= hours <= 9:
        return 0.0
    if (6 <= hours < 7) or (9 < hours <= 11):
        return 1.0
    return 2.0


def _clocks(choices: list[dict]) -> tuple[tuple[int, int] | None, tuple[int, int] | None]:
    bed = wake = None
    for choice in choices:
        match = CLOCK_RE.match(choice.get('choiceKey') or '')
        if not match:
            continue
        clock = (int(match.group(2)), int(match.group(3)))
        if match.group(1) == 'BED':
            bed = clock
        else:
            wake = clock
    return bed, wake


def _contrib_for_choice(scenario_id: str, node_id: str, choice_key: str) -> dict[str, float]:
    if CLOCK_RE.match(choice_key or ''):
        return {}
    return (
        CHOICE_REGISTRY
        .get(scenario_id, {})
        .get(node_id, {})
        .get(choice_key, {})
    )


def _score_social_likert(choices: list[dict]) -> dict[str, float]:
    buckets: dict[str, list[float]] = {
        'social_frequency': [],
        'perceived_support': [],
        'belonging': [],
        'loneliness': [],
    }
    for choice in choices:
        indicator = SOCIAL_NODE_INDICATOR.get(choice.get('nodeId', ''))
        if not indicator:
            continue
        buckets[indicator].append(LIKERT_SCORE.get(choice.get('choiceKey', ''), 1.5))

    raw: dict[str, float] = {}
    for key, values in buckets.items():
        raw[key] = sum(values) / len(values) if values else 0.0
    return raw


class WellbeingScorer:

    @staticmethod
    def score(session: GameSession, choices: list[dict]) -> WellbeingScore:
        weights = db.session.execute(
            db.select(ScoringWeight).filter_by(is_active=True)
        ).scalar_one_or_none()

        if not weights:
            raise RuntimeError('No active ScoringWeight found in database')

        scenario = session.scenario_id
        raw: dict[str, float] = {k: 0.0 for k in MAX_RAW}
        iw = weights.indicator_weights or {}

        if scenario == 'social-interaction':
            for key, value in _score_social_likert(choices).items():
                raw[key] = value
        else:
            for choice in choices:
                contrib = _contrib_for_choice(
                    scenario,
                    choice.get('nodeId', ''),
                    choice.get('choiceKey', ''),
                )
                for indicator, value in contrib.items():
                    if indicator in raw:
                        raw[indicator] += value

            if scenario == 'sleep-decisions':
                bed, wake = _clocks(choices)
                if bed and wake:
                    raw['sleep_q'] = _hours_score(_hours_asleep(*bed, *wake))

            # Reaction-time → anxiety proxy (assignment mainly; still computed)
            if choices:
                avg_rt = sum(c.get('reactionTimeMs', 0) for c in choices) / len(choices)
            else:
                avg_rt = 0.0

            rt_low = weights.rt_threshold_low_ms or 2000
            rt_mid = weights.rt_threshold_mid_ms or 4000
            rt_high = weights.rt_threshold_high_ms or 7000
            if avg_rt < rt_low:
                raw['anxiety_rt'] = 0.0
            elif avg_rt < rt_mid:
                raw['anxiety_rt'] = 2.5
            elif avg_rt < rt_high:
                raw['anxiety_rt'] = 6.0
            else:
                raw['anxiety_rt'] = 10.0

        def norm(key: str) -> float:
            ceiling = MAX_RAW.get(key) or 1.0
            return min(10.0, max(0.0, round(raw.get(key, 0.0) / ceiling * 10, 2)))

        if scenario == 'assignment-deadline':
            d_w = iw.get('deadline', {})
            # Response time and dropout are no longer indicators.
            # The three that remain keep their share and still fill 0–10.
            parts = {
                'avoidance': (norm('avoidance'), d_w.get('avoidance', 0.35)),
                'sleep_sacrifice': (norm('sleep'), d_w.get('sleep_sacrifice', 0.30)),
                'social_withdrawal': (norm('social'), d_w.get('social_withdrawal', 0.10)),
            }
            weight_sum = sum(weight for _, weight in parts.values()) or 1.0
            scenario_indicators = {key: score for key, (score, _) in parts.items()}
            composite = sum(score * weight for score, weight in parts.values()) / weight_sum
        elif scenario == 'sleep-decisions':
            s_w = iw.get('sleep', {})
            composite = (
                norm('routine') * s_w.get('routine', 0.40)
                + norm('sleep_q') * s_w.get('sleep_quality', 0.35)
                + norm('recovery') * s_w.get('recovery', 0.25)
            )
            scenario_indicators = {
                'routine': norm('routine'),
                'sleep_quality': norm('sleep_q'),
                'recovery': norm('recovery'),
            }
        else:  # social-interaction
            so_w = iw.get('social', {})
            composite = (
                norm('social_frequency') * so_w.get('social_frequency', 0.25)
                + norm('perceived_support') * so_w.get('perceived_support', 0.25)
                + norm('belonging') * so_w.get('belonging', 0.25)
                + norm('loneliness') * so_w.get('loneliness', 0.25)
            )
            scenario_indicators = {
                'social_frequency': norm('social_frequency'),
                'perceived_support': norm('perceived_support'),
                'belonging': norm('belonging'),
                'loneliness': norm('loneliness'),
            }

        composite = round(min(10.0, max(0.0, composite)), 2)

        if composite <= (weights.risk_band_low_max or 3.5):
            band = 'LOW'
        elif composite <= (weights.risk_band_mod_max or 6.5):
            band = 'MODERATE'
        else:
            band = 'HIGH'

        return WellbeingScore(
            session_id=session.id,
            avoidance_score=norm('avoidance'),
            sleep_sacrifice_score=min(10.0, norm('sleep') + norm('sleep_q')),
            anxiety_proxy_score=norm('anxiety_rt'),
            social_withdrawal_score=min(
                10.0,
                norm('social') + norm('loneliness') + norm('social_frequency'),
            ),
            irritability_score=0.0,
            catastrophising_score=norm('belonging'),
            resilience_failure_score=norm('perceived_support'),
            dropout_penalty=0.0 if session.completed else 10.0,
            composite_index=composite,
            risk_band=band,
            weight_version=f'{weights.version_label}+{REGISTRY_VERSION}',
            scenario_indicators=scenario_indicators,
        )
