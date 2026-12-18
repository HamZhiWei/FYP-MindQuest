from flask import Blueprint, Response, jsonify, request

from routes.auth import require_admin
from services.semester_report_pdf import build_semester_report_pdf
from services.storyline_analytics import (
    demographics,
    overview,
    period_filter_from_args,
    pss_comparison,
    scenario_detail,
)

storyline_bp = Blueprint('storyline_dashboard', __name__)


@storyline_bp.route('/storyline/overview', methods=['GET'])
@require_admin
def storyline_overview():
    return jsonify(overview(period_filter_from_args(request.args)))


@storyline_bp.route('/storyline/demographics', methods=['GET'])
@require_admin
def storyline_demographics():
    return jsonify(demographics(period_filter_from_args(request.args)))


@storyline_bp.route('/storyline/pss-comparison', methods=['GET'])
@require_admin
def storyline_pss_comparison():
    return jsonify(pss_comparison(period_filter_from_args(request.args)))


@storyline_bp.route('/storyline/report.pdf', methods=['GET'])
@require_admin
def storyline_report_pdf():
    category = (request.args.get('educationCategory') or '').strip()
    semester_id = (request.args.get('semesterId') or '').strip() or None
    if semester_id == 'all':
        semester_id = None
    try:
        payload = build_semester_report_pdf(category, semester_id)
    except ValueError as exc:
        return jsonify({'error': str(exc)}), 400
    except Exception as exc:
        return jsonify({'error': str(exc)}), 500
    slug = ''.join(ch.lower() if ch.isalnum() else '-' for ch in category).strip('-')
    filename = f'mindquest-{slug}-report.pdf'
    return Response(
        payload,
        mimetype='application/pdf',
        headers={'Content-Disposition': f'attachment; filename="{filename}"'},
    )


@storyline_bp.route('/storyline/scenarios/<scenario_id>', methods=['GET'])
@require_admin
def storyline_scenario(scenario_id):
    payload = scenario_detail(scenario_id, period_filter_from_args(request.args))
    if payload is None:
        return jsonify({'error': 'Unknown scenario'}), 404
    return jsonify(payload)
