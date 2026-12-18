from flask import Blueprint, jsonify

from routes.auth import require_admin
from services.pss_config_admin import pss_config_payload

pss_config_bp = Blueprint('pss_config', __name__)


@pss_config_bp.route('/pss-config', methods=['GET'])
@require_admin
def get_pss_config():
    return jsonify(pss_config_payload())
