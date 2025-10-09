from flask import Blueprint, request, jsonify
from app import mongo
from services.squad_service import *
from decorators.auth_decorators import token_required

squad_bp = Blueprint('squad_bp', __name__)


# ----------------- Rutas de Equipos (Squads) -----------------
@squad_bp.route('/admin/tournaments/<tournamentId>/squads/create', methods=['POST'])
@token_required 
def admin_squads_create(current_user, tournamentId):
    if 'file' not in request.files:
        return jsonify({"message": "No se encontró el archivo 'file' en la solicitud"}), 400
    
    excel_file = request.files['file']
    
    if excel_file.filename == '':
        return jsonify({"message": "El archivo está vacío"}), 400
    
    if not excel_file.filename.endswith(('.xlsx', '.xls')):
        return jsonify({"message": "Formato de archivo no soportado. Debe ser .xlsx o .xls"}), 400

    message, status_code = process_excel_and_create_squads(mongo, excel_file, tournamentId)
    
    return jsonify(message), status_code

# [MODIFICADA] Obtener todos los equipos de un torneo (usando GET)
@squad_bp.route('/admin/tournaments/<tournamentId>/squads', methods=['GET'])
@token_required 
def get_admin_squads(current_user, tournamentId):
    squads, status_code = get_admin_squads_all(mongo, tournamentId)
    return jsonify(squads), status_code

# --------- NUEVAS RUTAS A PARTIR DE TU SERVICIO ---------

# [NUEVA] Obtener un equipo específico por su ID
@squad_bp.route('/admin/squads/<squadId>', methods=['GET'])
@token_required
def get_squad_by_id(current_user, squadId):
    squad, status_code = get_admin_squads_byId(mongo, squadId)
    return jsonify(squad), status_code

# [NUEVA] Actualizar un equipo específico por su ID
@squad_bp.route('/admin/squads/<squadId>', methods=['PUT'])
@token_required
def update_squad_by_id(current_user, squadId):
    data = request.json
    message, status_code = admin_update_squad_byId(mongo, squadId, data)
    return jsonify(message), status_code

# [NUEVA] Eliminar un equipo específico por su ID
@squad_bp.route('/admin/squads/<squadId>', methods=['DELETE'])
@token_required
def delete_squad_by_id(current_user, squadId):
    message, status_code = admin_delete_squad_byId(mongo, squadId)
    return jsonify(message), status_code

# [NUEVA] Obtener las estadísticas de los equipos de un torneo
@squad_bp.route('/admin/tournaments/<tournamentId>/squads/statistics', methods=['GET'])
@token_required
def get_squad_statistics(current_user, tournamentId):
    statistics, status_code = get_squad_statistics_by_tournament(mongo, tournamentId)
    return jsonify(statistics), status_code

