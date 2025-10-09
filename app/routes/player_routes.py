from flask import Blueprint, request, jsonify
from app import mongo
from services.player_service import *
from decorators.auth_decorators import token_required

player_bp = Blueprint('player_bp', __name__)

# [NUEVA] Crear jugadores para un equipo desde un archivo Excel
@player_bp.route('/admin/squads/<squadId>/players/create', methods=['POST'])
@token_required 
def create_players_from_excel(current_user, squadId):
    # El ID del torneo se puede obtener a través del equipo (squad) o pasarlo como query param.
    # Por ahora, asumiremos que se debe encontrar primero el equipo para obtener el tournamentId.
    squad = mongo.squads.find_one({"_id": ObjectId(squadId)})
    if not squad:
        return jsonify({"message": "Equipo no encontrado"}), 404
    
    tournamentId = str(squad['tournamentId'])

    if 'file' not in request.files:
        return jsonify({"message": "No se encontró el archivo 'file' en la solicitud"}), 400
    
    excel_file = request.files['file']
    
    if excel_file.filename == '':
        return jsonify({"message": "El archivo está vacío"}), 400
    
    if not excel_file.filename.endswith(('.xlsx', '.xls')):
        return jsonify({"message": "Formato de archivo no soportado. Debe ser .xlsx o .xls"}), 400

    # Aquí usamos la colección 'players' según la recomendación
    message, status_code = process_excel_and_create_players(mongo, excel_file, tournamentId, squadId)
    
    return jsonify(message), status_code

# [NUEVA] Obtener todos los jugadores de un equipo específico
@player_bp.route('/admin/squads/<squadId>/players', methods=['GET'])
@token_required
def get_players_by_squad(current_user, squadId):
    players, status_code = get_all_players(mongo, squadId)
    return jsonify(players), status_code

# [NUEVA] Obtener, actualizar y eliminar un jugador específico por su ID
@player_bp.route('/admin/players/<playerId>', methods=['GET', 'PUT', 'DELETE'])
@token_required
def manage_player(current_user, playerId):
    if request.method == 'GET':
        player, status_code = get_player(mongo, playerId)
        return jsonify(player), status_code
    
    elif request.method == 'PUT':
        data = request.json
        message, status_code = update_player(mongo, playerId, data)
        return jsonify(message), status_code
    
    elif request.method == 'DELETE':
        message, status_code = delete_player(mongo, playerId)
        return jsonify(message), status_code

# [NUEVA] Obtener las estadísticas de los jugadores de un torneo
@player_bp.route('/admin/tournaments/<tournamentId>/players/statistics', methods=['GET'])
@token_required
def get_player_statistics(current_user, tournamentId):
    statistics, status_code = get_player_statistics_by_tournament(mongo, tournamentId)
    return jsonify(statistics), status_code
