# config.py
import os
from dotenv import load_dotenv
from pymongo import MongoClient

# Carga las variables de entorno
load_dotenv()

# Realiza la conexión con MongoDB
def get_db_connection():
    try:
        client = MongoClient(os.environ.get('MONGO_URI'))
        client.admin.command('ping')  # Verifica la conexión
        print("¡Conexión a MongoDB exitosa!")
        return client.store  # Devuelve la base de datos
    except Exception as e:
        print(f"Error al conectar o ejecutar la operación: {e}")
        return None
