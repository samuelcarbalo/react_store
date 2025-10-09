# services/auth_service.py
from datetime import datetime, timedelta, timezone
from flask import current_app
from flask_bcrypt import generate_password_hash, check_password_hash
import jwt
from bson import ObjectId

def register_user(mongo, username, email, password):
    # Verificar si el usuario ya existe
    if mongo.users.find_one({"email": email}):
        return {"message": "El email ya está en uso"}, 409
    if username and password:
        # Hashear contraseña y guardar en la base de datos
        hashed_password = generate_password_hash(password).decode('utf-8')
        mongo.users.insert_one({
            "username": username,
            "email": email,
            "password": hashed_password
        })
        return {"message": "Usuario registrado exitosamente"}, 201
    else:
        return {"message": "Usuario No registrado"}, 400

def login_user(mongo, email, password):
    user = mongo.users.find_one({"email": email})
    # Verificar usuario y contraseña
    if user and check_password_hash(user['password'], password):
        print(user)
        # Crear el token JWT
        exp_time = datetime.now(timezone.utc) + timedelta(minutes=30)
        payload = {
            "sub": str(user['_id']),  # Convertir ObjectId a string
            "username": user['username'],
            "exp": exp_time,
            "iat": datetime.now(timezone.utc)
        }
        token = jwt.encode(payload, current_app.config['SECRET_KEY'], algorithm="HS256")
        return {"token": token, "user": user}, 200

    return {"message": "Email o contraseña incorrectos"}, 401
def profile_user(mongo, email):
    user = mongo.users.find_one({"email": email})

    # Verificar usuario y contraseña
    if user:
        # Crear el token JWT
        user['_id'] = str(user['_id'])
        return {"user": user}, 200

    return {"message": "Email o contraseña incorrectos"}, 401


