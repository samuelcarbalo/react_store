import pandas as pd
from io import BytesIO
from bson import ObjectId
from bson.errors import InvalidId

# La función original de CREACIÓN masiva (ya la tienes)
def process_excel_and_create_players(mongo, excel_file_stream, tournamentId, squadId):
    """
    Recibe el stream de un archivo Excel, lo convierte en JSON 
    y guarda los registros como jugadores en MongoDB.
    """
    if not excel_file_stream:
        return {"message": "Stream del archivo no encontrado"}, 400

    try:
        # Lee el archivo Excel usando pandas.
        df = pd.read_excel(BytesIO(excel_file_stream.read()))
        
        # ... (código para limpiar columnas) ...
        df.columns = [col.lower().replace(' ', '_') for col in df.columns]
        
        squad_list = df.to_dict(orient='records')

        if not squad_list:
            return {"message": "El archivo Excel está vacío o es inválido"}, 400

        # Prepara los datos para la inserción
        for player in squad_list:
            current_stats = {
                "goals_for": 0, "goals_against": 0, "pj": 0,
                "wins": 0, "red_cards": 0, "yellow_cards": 0, 
                "draws": 0, "losses": 0 # Corregí el 'draws' duplicado por si acaso.
            }
            player["career_stats"] = current_stats
            player["tournamentId"] = ObjectId(tournamentId)
            player["squadId"] = ObjectId(squadId) # Esto sugiere que cada fila es un JUGADOR de un SQUAD

        # CREATE: Inserción en MongoDB
        mongo.db.squads.insert_many(squad_list)

        return {"message": f"Se han registrado {len(squad_list)} jugadores exitosamente"}, 201

    except Exception as e:
        return {"message": f"Error al procesar el archivo Excel: {str(e)}"}, 500

# --------------------------------------------------------------------------------
# Funciones para completar el CRUD: READ, UPDATE y DELETE
# --------------------------------------------------------------------------------

## 1. READ (Lectura)

def get_player(mongo, player_id):
    """
    Recupera un jugador específico por su ID.
    """
    try:
        player = mongo.db.squads.find_one({"_id": ObjectId(player_id)})
        
        if player:
            # Convierte el ObjectId a string para una respuesta JSON válida
            player['_id'] = str(player['_id']) 
            if 'tournamentId' in player: player['tournamentId'] = str(player['tournamentId'])
            if 'squadId' in player: player['squadId'] = str(player['squadId'])
            return player, 200
        else:
            return {"message": "Jugador no encontrado"}, 404
            
    except Exception as e:
        return {"message": f"ID de jugador inválido: {str(e)}"}, 400

def get_all_players(mongo, squadId=None):
    """
    Recupera todos los jugadores. Opcionalmente, filtra por squadId.
    """
    query = {}
    if squadId:
        try:
            query["squadId"] = ObjectId(squadId)
        except:
            return {"message": "ID de equipo inválido"}, 400

    players_cursor = mongo.db.squads.find(query)
    
    player_list = []
    for player in players_cursor:
        # Convierte ObjectIds a string
        player['_id'] = str(player['_id'])
        if 'tournamentId' in player: player['tournamentId'] = str(player['tournamentId'])
        if 'squadId' in player: player['squadId'] = str(player['squadId'])
        player_list.append(player)
        
    return player_list, 200

## 2. UPDATE (Actualización)

def update_player(mongo, player_id, data):
    """
    Actualiza los campos de un jugador específico.
    """
    try:
        # Asegúrate de que no se intenten actualizar campos como _id
        data.pop('_id', None) 
        
        # Las actualizaciones de MongoDB se especifican con operadores como '$set'
        result = mongo.db.squads.update_one(
            {"_id": ObjectId(player_id)},
            {"$set": data}
        )

        if result.matched_count == 0:
            return {"message": "Jugador no encontrado"}, 404
        
        if result.modified_count == 0:
            return {"message": "Jugador encontrado, pero no se realizaron cambios (los datos son idénticos)"}, 200
            
        return {"message": "Jugador actualizado exitosamente"}, 200
        
    except Exception as e:
        return {"message": f"Error al actualizar el jugador: {str(e)}"}, 500

## 3. DELETE (Eliminación)

def delete_player(mongo, player_id):
    """
    Elimina un jugador específico por su ID.
    """
    try:
        result = mongo.db.squads.delete_one({"_id": ObjectId(player_id)})
        
        if result.deleted_count == 0:
            return {"message": "Jugador no encontrado"}, 404
        
        return {"message": "Jugador eliminado exitosamente"}, 200
        
    except Exception as e:
        return {"message": f"ID de jugador inválido: {str(e)}"}, 400
    

def get_player_statistics_by_tournament(mongo, tournament_id):
    """
    Obtiene los 8 mejores jugadores de un torneo según diversas estadísticas
    utilizando el aggregation pipeline de MongoDB para mayor eficiencia.
    """
    try:
        # Validar el ObjectId al inicio
        tournament_obj_id = ObjectId(tournament_id)

        # Mapeo de las claves de la respuesta a los campos de la base de datos.
        # Esto hace el código más legible y fácil de mantener.
        player_stats_of_interest = {
            "top_scorers": "career_stats.goals_for",
            "most_yellow_cards": "career_stats.yellow_cards",
            "most_red_cards": "career_stats.red_cards",
            "most_games_played": "career_stats.pj"
        }

        statistics_response = {}

        # Iteramos sobre cada estadística que nos interesa
        for response_key, db_field in player_stats_of_interest.items():
            
            # Creamos el pipeline de agregación para cada estadística
            pipeline = [
                # 1. Filtrar solo jugadores del torneo correcto
                {"$match": {"tournamentId": tournament_obj_id}},
                # 2. Ordenar por la estadística de interés (de mayor a menor)
                {"$sort": {db_field: -1}},
                # 3. Limitar el resultado a los 8 mejores
                {"$limit": 8}
            ]

            # Ejecutar la agregación en la colección (aquí se usa 'squads' según tu código)
            top_players_cursor = mongo.db.squads.aggregate(pipeline)

            # Procesar y serializar los resultados para la respuesta JSON
            player_list = []
            for player in top_players_cursor:
                player['_id'] = str(player['_id'])
                if 'tournamentId' in player: player['tournamentId'] = str(player['tournamentId'])
                if 'squadId' in player: player['squadId'] = str(player['squadId'])
                player_list.append(player)
            
            statistics_response[response_key] = player_list

        return statistics_response, 200

    except InvalidId:
        return {"message": "ID de torneo inválido"}, 400
    except Exception as e:
        return {"message": f"Ocurrió un error al obtener las estadísticas: {str(e)}"}, 500