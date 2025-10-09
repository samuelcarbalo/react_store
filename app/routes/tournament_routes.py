from flask import Blueprint, request, jsonify
from app import mongo
from services.tournament_service import (
    get_all_tournaments, get_tournaments_admin, create_tournament,
    get_tournament_by_id, update_tournament, delete_tournament
)
from decorators.auth_decorators import token_required

tournament_bp = Blueprint('tournament_bp', __name__)

@tournament_bp.route('/tournaments', methods=['GET'])
def get_public_tournaments():
    tournaments, status_code = get_all_tournaments(mongo)
    return jsonify(tournaments), status_code

@tournament_bp.route('/admin/tournaments', methods=['GET', 'POST'])
@token_required
def manage_admin_tournaments(current_user):
    if request.method == 'GET':
        tournaments, status_code = get_tournaments_admin(mongo, current_user['email'])
        return jsonify(tournaments), status_code

    if request.method == 'POST':
        data = request.json
        data['email'] = current_user['email'] 
        message, status_code = create_tournament(mongo, data)
        return jsonify(message), status_code

@tournament_bp.route('/admin/tournaments/<_id>', methods=['GET', 'PUT', 'DELETE'])
@token_required
def manage_single_tournament(current_user, _id):
    if request.method == 'GET':
        tournament, status_code = get_tournament_by_id(mongo, _id)
        return jsonify(tournament), status_code
    
    if request.method == 'PUT':
        data = request.json
        message, status_code = update_tournament(mongo, _id, data)
        return jsonify(message), status_code
        
    if request.method == 'DELETE':
        message, status_code = delete_tournament(mongo, _id)
        return jsonify(message), status_code