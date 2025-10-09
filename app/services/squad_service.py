# services/squad_service.py
import pandas as pd
from io import BytesIO
from bson import ObjectId
from bson.errors import InvalidId # Es buena práctica importar el error específico

def process_excel_and_create_squads(mongo, excel_file_stream, tournamentId):
    """
    Recibe el stream de un archivo Excel, lo convierte en JSON 
    y guarda los registros como squads en MongoDB.
    
    El Excel debe tener columnas que coincidan con la estructura de tu modelo de Squads.
    """
    
    if not excel_file_stream:
        return {"message": "Stream del archivo no encontrado"}, 400

    try:
        # Lee el archivo Excel usando pandas. 
        # file_stream.read() obtiene el contenido binario del archivo.
        df = pd.read_excel(BytesIO(excel_file_stream.read()))
        
        # Opcional: Estandarizar nombres de columnas si es necesario
        df.columns = [col.lower().replace(' ', '_') for col in df.columns]
        
        # Convierte el DataFrame de pandas a una lista de diccionarios (formato JSON)
        squad_list = df.to_dict(orient='records')

        if not squad_list:
            return {"message": "El archivo Excel está vacío o es inválido"}, 400

        # Inserta todos los registros en la colección 'squads' de MongoDB
        # Nota: La inserción a granel es más eficiente que insert_one en un bucle.
        for squad in squad_list:
            # CORRECCIÓN: Se eliminó la clave "draws" duplicada.
            current_stats = {
                "goals_for": 0,
                "goals_against": 0,
                "pj": 0,
                "wins": 0,
                "red_cards": 0,
                "yellow_cards": 0,
                "draws": 0,
                "losses": 0
            }
            squad["current_stats"] = current_stats
            squad["players_ids"] = []
            squad["tournamentId"] = ObjectId(tournamentId)

        mongo.squads.insert_many(squad_list)

        return {"message": f"Se han registrado {len(squad_list)} equipos exitosamente"}, 201

    except FileNotFoundError:
        return {"message": "Archivo no encontrado"}, 400
    except Exception as e:
        # Manejar errores de formato de Excel o de Pandas
        return {"message": f"Error al procesar el archivo Excel: {str(e)}"}, 500

def get_admin_squads_all(mongo, _id):
    try:
        squads = list(mongo.squads.find({"tournamentId": ObjectId(_id)}))
        # CORRECCIÓN: Se cambió squads["_id"] por sq["_id"] dentro del bucle.
        for sq in squads:
            sq["_id"] = str(sq["_id"])
            sq["tournamentId"] = str(sq["tournamentId"])
        return squads, 200
    except InvalidId:
        return {"message": "ID de torneo inválido"}, 400
    except Exception as e:
        return {"message": f"Ocurrió un error: {e}"}, 500
    
def get_admin_squads_byId(mongo, _id):
    try:
        squad = mongo.squads.find_one({"_id": ObjectId(_id)}) # Cambiado a "squad" para claridad
        if squad:
            squad["_id"] = str(squad["_id"])
            squad["tournamentId"] = str(squad["tournamentId"])
            return squad, 200
        else:
            return {"message": "Equipo no encontrado"}, 404
    except InvalidId:
        return {"message": "ID de equipo inválido"}, 400
    except Exception as e:
        return {"message": f"Ocurrió un error: {e}"}, 500


def admin_update_squad_byId(mongo, _id, data):
    try:
        # Usamos find_one_and_update para ser más directos
        result = mongo.squads.update_one(
            {"_id": ObjectId(_id)},
            {"$set": data}
        )
        if result.matched_count > 0:
            return {"message": "succesfully updated"}, 200
        else:
            return {"message": "not found"}, 404
    except InvalidId:
        return {"message": "ID de equipo inválido"}, 400
    except Exception as e:
        return {"message": f"Error to update: {e}"}, 500
    
# NUEVA FUNCIÓN - Agrégala a tu archivo services/squad_service.py

def get_squad_statistics_by_tournament(mongo, tournament_id):
    """
    Obtiene y ordena los equipos de un torneo según diversas estadísticas.

    Devuelve un diccionario con una lista de equipos para cada estadística,
    ordenada de mayor a menor.
    """
    try:
        # 1. Obtener todos los equipos del torneo
        squads = list(mongo.squads.find({"tournamentId": ObjectId(tournament_id)}))

        if not squads:
            return {"message": "No se encontraron equipos para este torneo"}, 404

        # 2. Definir las claves de estadísticas que queremos ordenar
        stats_keys = [
            "goals_for", "goals_against", "pj", "wins", 
            "losses", "draws", "red_cards", "yellow_cards"
        ]
        
        statistics_response = {}

        # Función auxiliar para convertir ObjectIds a strings para la respuesta JSON
        def serialize_squad(squad):
            squad_copy = squad.copy() # Trabajar con una copia para no modificar el original
            squad_copy["_id"] = str(squad_copy["_id"])
            squad_copy["tournamentId"] = str(squad_copy["tournamentId"])
            return squad_copy

        # 3. Iterar sobre cada estadística y crear una lista ordenada
        for key in stats_keys:
            # Ordenar la lista de equipos por la clave actual de las estadísticas
            sorted_squads = sorted(
                squads,
                key=lambda s: s.get('current_stats', {}).get(key, 0),
                reverse=True
            )
            
            # Serializar la lista para que sea compatible con JSON
            serialized_list = [serialize_squad(s) for s in sorted_squads]
            
            # Agregar la lista ordenada al diccionario de respuesta
            statistics_response[f'top_{key}'] = serialized_list

        return statistics_response, 200

    except InvalidId:
        return {"message": "ID de torneo inválido"}, 400
    except Exception as e:
        return {"message": f"Ocurrió un error al obtener las estadísticas: {str(e)}"}, 500

def admin_delete_squad_byId(mongo, _id):
    """
    Elimina un equipo específico por su ID.
    """
    try:
        result = mongo.squads.delete_one({"_id": ObjectId(_id)})
        
        if result.deleted_count == 0:
            return {"message": "Equipo no encontrado"}, 404
        
        return {"message": "Equipo eliminado exitosamente"}, 200
        
    except InvalidId:
        return {"message": "ID de equipo inválido"}, 400
    except Exception as e:
        return {"message": f"Error al eliminar el equipo: {str(e)}"}, 500

