from flask import Blueprint, request, jsonify
from app import mongo # Importamos la instancia de mongo desde el app principal
from services.auth_service import register_user, login_user, profile_user
from decorators.auth_decorators import token_required

auth_bp = Blueprint('auth_bp', __name__)

@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.json
    response, status_code = register_user(mongo, data.get("username"), data.get("email"), data.get("password"))
    return jsonify(response), status_code

@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.json
    response, status_code = login_user(mongo, data.get("email"), data.get("password"))
    return jsonify(response), status_code

@auth_bp.route('/profile', methods=['GET'])
@token_required 
def profile(current_user):
    response, status_code = profile_user(mongo, current_user['email'])
    return jsonify(response), status_code