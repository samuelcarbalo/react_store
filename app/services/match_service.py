import pandas as pd
from io import BytesIO
from bson import ObjectId
from datetime import datetime, date, timedelta
from typing import Tuple, Any, List

# ----------------------------------------------------------------------
# 1. CREATE (Cargue Masivo por Excel)
# ----------------------------------------------------------------------

def process_excel_and_create_matches(mongo, excel_file_stream, tournamentId: str) -> Tuple[dict, int]:
    """
    Recibe el stream de un archivo Excel con la programación de encuentros.
    El Excel debe tener columnas para 'jornada', 'fecha', 'equipo_local' y 'equipo_visitante'.
    """
    if not excel_file_stream:
        return {"message": "Stream del archivo no encontrado"}, 400

    try:
        # Lee el archivo Excel. Se utiliza engine='openpyxl' si hay problemas
        df = pd.read_excel(BytesIO(excel_file_stream.read()))
        
        # Estandarizar nombres de columnas (Asumiendo 'Jornada', 'Fecha', 'Local', 'Visitante')
        df.columns = [col.lower().replace(' ', '_').strip() for col in df.columns]

        # Mapeo esperado de columnas:
        # 'jornada' -> matchday_number
        # 'fecha'   -> match_date
        # 'local'   -> team_local
        # 'visitante' -> team_visitor
        
        # Validar columnas mínimas
        required_cols = ['jornada', 'fecha', 'local', 'visitante']
        if not all(col in df.columns for col in required_cols):
             return {"message": f"Columnas faltantes. Se requieren: {', '.join(required_cols)}"}, 400

        match_list = df.to_dict(orient='records')

        if not match_list:
            return {"message": "El archivo Excel está vacío o es inválido"}, 400
        
        tournament_oid = ObjectId(tournamentId)

        encounters_to_insert = []
        for match in match_list:
            match_data = {
                "tournamentId": tournament_oid,
                "matchday_number": int(match.get('jornada')),
                "team_local": match.get('local'),
                "team_visitor": match.get('visitante'),
                "score_local": 0,
                "score_visitor": 0,
                "status": "scheduled", # o 'completed', 'postponed'
                "is_completed": False
            }
            
            # Convertir la fecha de Pandas (Timestamp) a objeto datetime de Python
            match_date = match.get('fecha')
            if isinstance(match_date, pd.Timestamp):
                match_data["match_date"] = match_date.to_pydatetime()
            elif isinstance(match_date, (date, datetime)):
                match_data["match_date"] = match_date
            else:
                # Intenta parsear la fecha si no es un tipo de fecha conocido
                 match_data["match_date"] = datetime.strptime(str(match_date).split()[0], '%Y-%m-%d')
            
            encounters_to_insert.append(match_data)

        # Inserción en MongoDB
        mongo.db.encounters.insert_many(encounters_to_insert)

        return {"message": f"Se han registrado {len(encounters_to_insert)} encuentros exitosamente"}, 201

    except Exception as e:
        return {"message": f"Error al procesar el archivo Excel o insertar encuentros: {str(e)}"}, 500

# ----------------------------------------------------------------------
# 2. READ (Lectura y Navegación de Jornadas)
# ----------------------------------------------------------------------

def _format_match(match: dict) -> dict:
    """Convierte ObjectIds y formatea la fecha para la respuesta JSON."""
    if match:
        match['_id'] = str(match['_id'])
        if 'tournamentId' in match:
            match['tournamentId'] = str(match['tournamentId'])
        # Formatear la fecha para mejor legibilidad en la respuesta JSON
        if isinstance(match.get('match_date'), datetime):
             match['match_date'] = match['match_date'].isoformat()
    return match

def get_matches_by_matchday_number(mongo, tournamentId: str, matchday_number: int) -> Tuple[List[dict], int]:
    """Recupera todos los encuentros de una jornada específica."""
    try:
        tournament_oid = ObjectId(tournamentId)
        matches_cursor = mongo.db.encounters.find({
            "tournamentId": tournament_oid,
            "matchday_number": int(matchday_number)
        }).sort("match_date", 1) # Ordenar por fecha

        match_list = [_format_match(match) for match in matches_cursor]
        
        if not match_list:
            return {"message": f"Jornada {matchday_number} no encontrada para este torneo"}, 404
            
        return match_list, 200
    except Exception as e:
        return {"message": f"Error al buscar jornada: {str(e)}"}, 400

def get_current_matchday_info(mongo, tournamentId: str) -> Tuple[List[dict], int]:
    """
    Trae la jornada que sea más relevante a la fecha actual:
    1. Si hay jornadas pendientes (match_date >= hoy): trae la primera de ellas.
    2. Si no hay pendientes (todas son pasadas): trae la última jornada completada.
    """
    try:
        tournament_oid = ObjectId(tournamentId)
        today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        
        # 1. Buscar la próxima jornada (fecha >= hoy)
        next_match = mongo.db.encounters.find_one(
            {"tournamentId": tournament_oid, "match_date": {"$gte": today}},
            sort=[("matchday_number", 1)]
        )
        
        if next_match:
            matchday_to_load = next_match['matchday_number']
        else:
            # 2. Si no hay próximas, buscar la última jornada pasada (fecha < hoy)
            last_match = mongo.db.encounters.find_one(
                {"tournamentId": tournament_oid, "match_date": {"$lt": today}},
                sort=[("matchday_number", -1)]
            )
            if last_match:
                matchday_to_load = last_match['matchday_number']
            else:
                # 3. No hay encuentros registrados
                return {"message": "No hay encuentros programados para este torneo"}, 404

        # Devolver todos los encuentros de esa jornada
        return get_matches_by_matchday_number(mongo, tournamentId, matchday_to_load)

    except Exception as e:
        return {"message": f"Error al determinar la jornada actual: {str(e)}"}, 500

def get_adjacent_matchday(mongo, tournamentId: str, current_matchday_number: int, direction: str) -> Tuple[List[dict], int]:
    """
    Busca la jornada inmediatamente siguiente ('next') o anterior ('prev').
    Devuelve la jornada encontrada o la actual si no hay más en la dirección indicada.
    """
    try:
        tournament_oid = ObjectId(tournamentId)
        current_number = int(current_matchday_number)

        # Lógica de búsqueda:
        # 'next': Buscar el número de jornada más pequeño (> current_number)
        # 'prev': Buscar el número de jornada más grande (< current_number)
        
        if direction == 'next':
            operator = "$gt"
            sort_order = 1
        elif direction == 'prev':
            operator = "$lt"
            sort_order = -1
        else:
            return {"message": "Dirección de navegación inválida. Use 'next' o 'prev'"}, 400

        next_matchday = mongo.db.encounters.find_one(
            {"tournamentId": tournament_oid, "matchday_number": {operator: current_number}},
            sort=[("matchday_number", sort_order)]
        )

        if next_matchday:
            return get_matches_by_matchday_number(mongo, tournamentId, next_matchday['matchday_number'])
        else:
            # Si no se encuentra, devuelve la jornada actual (o mensaje de límite)
            return {"message": f"No hay más jornadas en esa dirección. Mostrando jornada {current_number}."}, 200

    except Exception as e:
        return {"message": f"Error al navegar la jornada: {str(e)}"}, 500


# ----------------------------------------------------------------------
# 3. UPDATE (Actualización de Resultados/Status)
# ----------------------------------------------------------------------

def update_match_result(mongo, match_id: str, local_score: int, visitor_score: int, is_completed: bool = True) -> Tuple[dict, int]:
    """Actualiza el resultado y el estado de un encuentro."""
    try:
        match_oid = ObjectId(match_id)
        
        update_data = {
            "score_local": int(local_score),
            "score_visitor": int(visitor_score),
            "is_completed": is_completed,
            "status": "completed" if is_completed else "scheduled"
        }

        result = mongo.db.encounters.update_one(
            {"_id": match_oid},
            {"$set": update_data}
        )

        if result.matched_count == 0:
            return {"message": "Encuentro no encontrado"}, 404
        
        if result.modified_count == 0:
            return {"message": "Encuentro encontrado, pero no se realizaron cambios"}, 200
            
        return {"message": "Resultado del encuentro actualizado exitosamente"}, 200
        
    except Exception as e:
        return {"message": f"Error al actualizar el resultado: {str(e)}"}, 500

# ----------------------------------------------------------------------
# 4. DELETE (Eliminación)
# ----------------------------------------------------------------------

def delete_match(mongo, match_id: str) -> Tuple[dict, int]:
    """Elimina un encuentro específico por su ID."""
    try:
        match_oid = ObjectId(match_id)
        result = mongo.db.encounters.delete_one({"_id": match_oid})
        
        if result.deleted_count == 0:
            return {"message": "Encuentro no encontrado"}, 404
        
        return {"message": "Encuentro eliminado exitosamente"}, 200
        
    except Exception as e:
        return {"message": f"ID de encuentro inválido: {str(e)}"}, 400

def delete_matchday(mongo, tournamentId: str, matchday_number: int) -> Tuple[dict, int]:
    """Elimina todos los encuentros de una jornada específica."""
    try:
        tournament_oid = ObjectId(tournamentId)
        result = mongo.db.encounters.delete_many({
            "tournamentId": tournament_oid,
            "matchday_number": int(matchday_number)
        })
        
        if result.deleted_count == 0:
            return {"message": f"No se encontraron encuentros en la jornada {matchday_number} para eliminar"}, 404
        
        return {"message": f"Se eliminaron {result.deleted_count} encuentros de la jornada {matchday_number}."}, 200
        
    except Exception as e:
        return {"message": f"Error al eliminar la jornada: {str(e)}"}, 500