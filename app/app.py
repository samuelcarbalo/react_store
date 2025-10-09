# app.py (Versión optimizada)
from flask import Flask
from flask_cors import CORS
from config import get_db_connection
# Se crea la instancia de PyMongo aquí para que sea accesible globalmente
# y pueda ser importada por los blueprints.
mongo = get_db_connection()
app = Flask(__name__)
def create_app():
    """
    Application Factory: Crea y configura la instancia de la aplicación Flask.
    """
    app = Flask(__name__)

    # Inicializar extensiones
    CORS(app, resources={r"/*": {
        "origins": ["http://localhost:3000", "http://192.168.1.109:5173"], 
        "methods": ["GET", "POST", "PUT", "DELETE"]
    }})
    # --- Registrar Blueprints ---
    # Importar los blueprints dentro de la función para evitar importaciones circulares
    from routes.auth_routes import auth_bp
    from routes.tournament_routes import tournament_bp
    from routes.squad_routes import squad_bp
    from routes.player_routes import player_bp
    from routes.match_routes import match_bp

    app.register_blueprint(auth_bp, url_prefix='/') # Prefijo base para auth
    app.register_blueprint(tournament_bp, url_prefix='/api') # Prefijo para todas las rutas de torneos
    app.register_blueprint(squad_bp, url_prefix='/api')
    app.register_blueprint(player_bp, url_prefix='/api')
    app.register_blueprint(match_bp, url_prefix='/api')

    return app

if __name__ == '__main__':
    app = create_app()
    # app.run(debug=True)
    app.run(host='0.0.0.0', port=5000, debug=True)