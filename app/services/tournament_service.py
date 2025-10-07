# services/tournament_service.py
from bson import ObjectId

# --- CREATE ---

def create_tournament(mongo, data):
    """Inserta un nuevo documento de torneo en la base de datos."""
    try:
        result = mongo.db.tournaments.insert_one(data)
        return {"message": "Torneo registrado exitosamente", "id": str(result.inserted_id)}, 201
    except Exception as e:
        return {"message": f"Error al crear el torneo: {str(e)}"}, 500

# --- READ (Uno por ID) ---

def get_tournament_by_id(mongo, _id):
    """Busca y devuelve un torneo por su ObjectId."""
    try:
        tournament = mongo.db.tournaments.find_one({"_id": ObjectId(_id)})
        
        if not tournament:
            return {"message": "Torneo no encontrado"}, 404
        
        # Asegurarse de que el ObjectId sea devuelto como string
        tournament['_id'] = str(tournament['_id'])
        return tournament, 200
    except:
        return {"message": "ID de torneo inválido"}, 400

# --- READ (Uno o más por Administrador, ¡Corregido!) ---
# Nota: get_tournaments_admin debe usar 'find' para obtener múltiples resultados.

def get_tournaments_admin(mongo, email):
    """Busca y devuelve todos los torneos asociados a un email de administrador."""
    try:
        # Usamos .find() para obtener potencialmente múltiples torneos
        tournaments_cursor = mongo.db.tournaments.find({"email": email})
        
        tournaments_list = []
        for tournament in tournaments_cursor:
            # Asegurarse de que el ObjectId sea devuelto como string
            tournament['_id'] = str(tournament['_id'])
            tournaments_list.append(tournament)
            
        if not tournaments_list:
             return {"message": "No se encontraron torneos para este administrador"}, 404
             
        return tournaments_list, 200
    except Exception as e:
        # Manejo de error más genérico
        return {"message": f"Error al buscar torneos por administrador: {str(e)}"}, 500


# ----------------------------------------------------------------------
# FUNCIONES AGREGADAS PARA COMPLETAR CRUD: READ ALL, UPDATE y DELETE
# ----------------------------------------------------------------------


# --- READ (Todos) ---

def get_all_tournaments(mongo):
    """Busca y devuelve la lista de todos los torneos."""
    try:
        tournaments_cursor = mongo.db.tournaments.find({})
        
        tournament_list = []
        for tournament in tournaments_cursor:
            # Convierte ObjectId a string
            tournament['_id'] = str(tournament['_id'])
            tournament_list.append(tournament)
            
        return tournament_list, 200
    except Exception as e:
        return {"message": f"Error al obtener todos los torneos: {str(e)}"}, 500


# --- UPDATE ---

def update_tournament(mongo, _id, data):
    """Actualiza los campos de un torneo específico por su ObjectId."""
    try:
        # Quita el _id si viene en los datos para evitar errores de actualización
        data.pop('_id', None) 
        
        result = mongo.db.tournaments.update_one(
            {"_id": ObjectId(_id)},
            {"$set": data} # Usa $set para actualizar solo los campos provistos
        )

        if result.matched_count == 0:
            return {"message": "Torneo no encontrado"}, 404
        
        if result.modified_count == 0:
            return {"message": "Torneo encontrado, pero no se realizaron cambios"}, 200
            
        return {"message": "Torneo actualizado exitosamente"}, 200
        
    except Exception as e:
        return {"message": f"Error al actualizar el torneo: {str(e)}"}, 500


# --- DELETE ---

def delete_tournament(mongo, _id):
    """Elimina un torneo específico por su ObjectId."""
    try:
        result = mongo.db.tournaments.delete_one({"_id": ObjectId(_id)})
        
        if result.deleted_count == 0:
            return {"message": "Torneo no encontrado"}, 404
        
        return {"message": "Torneo eliminado exitosamente"}, 200
        
    except Exception as e:
        return {"message": f"ID de torneo inválido: {str(e)}"}, 400
    

    