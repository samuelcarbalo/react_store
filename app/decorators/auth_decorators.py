# decorators/auth_decorators.py
import jwt
from functools import wraps
from flask import request, jsonify, current_app

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        # Obtener el token del encabezado de la solicitud
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({"message": "Token no proporcionado o inválido"}), 401
        
        token = auth_header.split(" ")[1]

        try:
            # Decodificar el token y verificar su validez
            current_app.logger.info("SECRET KEY: %s", current_app.config['SECRET_KEY'])
            payload = jwt.decode(token, current_app.config['SECRET_KEY'], algorithms=["HS256"])
            # Pasar la información del usuario a la función decorada
            request.user_payload = payload
        except jwt.ExpiredSignatureError:
            return jsonify({"message": "Token expirado"}), 401
        except jwt.InvalidTokenError:
            return jsonify({"message": "Token inválido"}), 401
        
        return f(*args, **kwargs)
    return decorated