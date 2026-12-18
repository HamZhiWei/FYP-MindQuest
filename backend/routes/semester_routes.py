from flask import Blueprint, g, jsonify, request

from extensions import db
from models.semester import Semester
from routes.auth import require_admin
from services.semester_admin import (
    backfill_semester,
    create_semester,
    list_semesters,
    set_current,
    update_semester,
)

semesters_bp = Blueprint('semesters', __name__)


def _bad(exc: ValueError):
    return jsonify({'error': str(exc)}), 400


@semesters_bp.route('/semesters', methods=['GET'])
@require_admin
def get_semesters():
    category = (request.args.get('educationCategory') or '').strip() or None
    q = (request.args.get('q') or '').strip() or None
    page_raw = (request.args.get('page') or '').strip()
    per_raw = (request.args.get('per_page') or request.args.get('perPage') or '').strip()
    page = int(page_raw) if page_raw.isdigit() else None
    per_page = int(per_raw) if per_raw.isdigit() else 5
    return jsonify(list_semesters(category, q, page, per_page))


@semesters_bp.route('/semesters', methods=['POST'])
@require_admin
def post_semester():
    data = request.get_json(silent=True) or {}
    try:
        semester = create_semester(
            data.get('name'),
            g.current_user,
            data.get('educationCategory'),
            data,
        )
    except ValueError as exc:
        return _bad(exc)
    except Exception as exc:
        return jsonify({'error': str(exc)}), 500
    return jsonify(semester.to_dict()), 201


@semesters_bp.route('/semesters/<semester_id>', methods=['PATCH'])
@require_admin
def patch_semester(semester_id):
    semester = db.session.get(Semester, semester_id)
    if semester is None:
        return jsonify({'error': 'Semester not found'}), 404
    try:
        update_semester(semester, request.get_json(silent=True) or {}, g.current_user)
    except ValueError as exc:
        return _bad(exc)
    return jsonify(semester.to_dict())


@semesters_bp.route('/semesters/<semester_id>/current', methods=['POST'])
@require_admin
def post_semester_current(semester_id):
    semester = db.session.get(Semester, semester_id)
    if semester is None:
        return jsonify({'error': 'Semester not found'}), 404
    set_current(semester, g.current_user)
    return jsonify(semester.to_dict())


@semesters_bp.route('/semesters/<semester_id>/backfill', methods=['POST'])
@require_admin
def post_semester_backfill(semester_id):
    semester = db.session.get(Semester, semester_id)
    if semester is None:
        return jsonify({'error': 'Semester not found'}), 404
    updated = backfill_semester(semester, g.current_user)
    return jsonify({'updated': updated})
