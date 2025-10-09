from flask import Blueprint, request, jsonify
from app import mongo
from services.match_service import (
    process_excel_and_create_matches, get_current_matchday_info, get_matches_by_matchday_number,
    get_adjacent_matchday, update_match_result, delete_match, delete_matchday
)
from decorators.auth_decorators import token_required

match_bp = Blueprint('match_bp', __name__)


@match_bp.route('/admin/tournaments/<tournamentId>/matches/create', methods=['POST'])
@token_required 
def create_matches_from_excel(current_user, tournamentId):
    if 'file' not in request.files:
        return jsonify({"message": "No se encontró el archivo 'file' en la solicitud"}), 400
    
    excel_file = request.files['file']
    if excel_file.filename == '':
        return jsonify({"message": "El archivo está vacío"}), 400
    
    message, status_code = process_excel_and_create_matches(mongo, excel_file, tournamentId)
    return jsonify(message), status_code

# [NUEVA] Obtener la jornada actual o más relevante de un torneo
@match_bp.route('/admin/tournaments/<tournamentId>/matches/current', methods=['GET'])
@token_required
def get_current_matchday(current_user, tournamentId):
    matches, status_code = get_current_matchday_info(mongo, tournamentId)
    return jsonify(matches), status_code

# [NUEVA] Obtener los encuentros de una jornada específica
@match_bp.route('/admin/tournaments/<tournamentId>/matchday/<int:matchday_number>', methods=['GET'])
@token_required
def get_matchday(current_user, tournamentId, matchday_number):
    matches, status_code = get_matches_by_matchday_number(mongo, tournamentId, matchday_number)
    return jsonify(matches), status_code

# [NUEVA] Navegar a la jornada siguiente o anterior
@match_bp.route('/admin/tournaments/<tournamentId>/matchday/<int:current_matchday_number>/navigate', methods=['GET'])
@token_required
def navigate_matchday(current_user, tournamentId, current_matchday_number):
    direction = request.args.get('direction') # Obtener 'next' o 'prev' de la URL (?direction=next)
    if not direction:
        return jsonify({"message": "Debe proporcionar un parámetro 'direction' ('next' o 'prev')"}), 400

    matches, status_code = get_adjacent_matchday(mongo, tournamentId, current_matchday_number, direction)
    # El servicio ya devuelve un mensaje si no hay más jornadas, así que lo reenviamos
    return jsonify(matches), status_code

# [NUEVA] Actualizar el resultado de un encuentro específico
@match_bp.route('/admin/matches/<match_id>', methods=['PUT'])
@token_required
def update_match(current_user, match_id):
    data = request.json
    try:
        local_score = data['score_local']
        visitor_score = data['score_visitor']
        is_completed = data.get('is_completed', True) # Por defecto, si se actualiza, se completa
    except KeyError:
        return jsonify({"message": "Faltan los campos 'score_local' y 'score_visitor'"}), 400
    
    message, status_code = update_match_result(mongo, match_id, local_score, visitor_score, is_completed)
    return jsonify(message), status_code

# [NUEVA] Eliminar un encuentro específico
@match_bp.route('/admin/matches/<match_id>', methods=['DELETE'])
@token_required
def delete_single_match(current_user, match_id):
    message, status_code = delete_match(mongo, match_id)
    return jsonify(message), status_code

# [NUEVA] Eliminar todos los encuentros de una jornada
@match_bp.route('/admin/tournaments/<tournamentId>/matchday/<int:matchday_number>', methods=['DELETE'])
@token_required
def delete_entire_matchday(current_user, tournamentId, matchday_number):
    message, status_code = delete_matchday(mongo, tournamentId, matchday_number)
    return jsonify(message), status_code


