from flask import Flask, request, jsonify
from flask_pymongo import PyMongo
from flask_cors import CORS
from config import Config
from decorators.auth_decorators import token_required
from services.auth_service import *
from services.tournament_service import create_tournament, get_tournament_by_id
# Importar el nuevo servicio
from services.squad_service import * 

# Inicializar la aplicación
app = Flask(__name__)
app.config.from_object(Config)

# Configurar CORS y la base de datos
CORS(app, resources={r"/*": {"origins": "http://localhost:3000", "methods": ["GET", "POST", "PUT", "DELETE"]}})
mongo = PyMongo(app)

# ----------------- Rutas de Autenticación (Existentes) -----------------
# ... register, login, profile ...
@app.route('/register', methods=['POST'])
def register():
    data = request.json
    username = data["username"]
    email = data["email"]
    password = data["password"]
    response, status_code = register_user(mongo, username, email, password)
    return jsonify(response), status_code
@app.route('/register', methods=['POST'])
def login():
    data = request.json
    email = data["email"]
    password = data["password"]
    response, status_code = login_user(mongo, email, password)
    return jsonify(response), status_code

@app.route('/profile', methods=['POST'])
@token_required 
def profile():
    data = request.json
    username = data["username"]
    email = data["email"]
    response, status_code = profile_user(mongo, email)
    return jsonify(response), status_code


# ----------------- Rutas de Torneos (Existentes) -----------------
@app.route('/admin/tournaments/create', methods=['POST'])
@token_required 
def admin_tournaments_create():
    data = request.json
    message, status_code = create_tournament(mongo, data)
    return jsonify(message), status_code

@app.route('/admin/tournament', methods=['POST'])
@token_required
def get_admin_tournaments():
    data = request.json
    _id = data.get('id')
    tournament, status_code = get_tournament_by_id(mongo, _id)
    return jsonify(tournament), status_code

# ----------------- NUEVA RUTA PARA CARGA DE EXCEL -----------------

@app.route('/admin/tournaments/<tournamentId>/squads/create', methods=['POST'])
@token_required 
def admin_squads_create(tournamentId):
    # 1. Verificar si se ha enviado un archivo llamado 'file'
    if 'file' not in request.files:
        return jsonify({"message": "No se encontró el archivo 'file' en la solicitud"}), 400
    
    excel_file = request.files['file']
    
    # 2. Verificar que el archivo no esté vacío y sea un Excel
    if excel_file.filename == '':
        return jsonify({"message": "El archivo está vacío"}), 400
    
    # Opcional: Validar la extensión (solo .xlsx, .xls)
    if not excel_file.filename.endswith(('.xlsx', '.xls')):
        return jsonify({"message": "Formato de archivo no soportado. Debe ser .xlsx o .xls"}), 400

    # 3. Llamar al servicio para procesar el archivo
    # La función process_excel_and_create_squads recibe el objeto FileStorage.
    message, status_code = process_excel_and_create_squads(mongo, excel_file, tournamentId)
    
    return jsonify(message), status_code

@app.route('/admin/tournaments/<tournamentId>/squads/', methods=['POST'])
@token_required 
def get_admin_squads(tournamentId):
    squads, status_code = get_admin_squads_all(mongo, tournamentId)
    return jsonify(squads), status_code




if __name__ == '__main__':
    app.run(debug=True)
