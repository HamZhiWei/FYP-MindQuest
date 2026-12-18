"""Shared parsing helpers for tip admin routes."""

from data.tips_metadata import validate_tip_mapping


def parse_indicator(raw) -> str | None:
    if raw is None:
        return None
    value = str(raw).strip()
    return value or None


def parse_tip_fields(scenario_id: str, data: dict) -> tuple[str | None, str | None, str | None]:
    """Return (indicator, pss_items, error_message). PSS tags are no longer stored."""
    indicator = parse_indicator(data.get('indicator'))
    error = validate_tip_mapping(scenario_id, indicator)
    return indicator, None, error
