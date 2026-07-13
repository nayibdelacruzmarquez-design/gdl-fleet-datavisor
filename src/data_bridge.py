import sqlite3
import logging
from typing import List, Dict, Any
from src.api_mock import TelemetryAPIMock

logging.basicConfig(filename="app.log", level=logging.ERROR,
                    format="%(asctime)s:%(levelname)s:%(message)s")


class DataBridge:
    def __init__(self, db_path: str, api_client: TelemetryAPIMock):
        self.db_path = db_path
        self.api_client = api_client

    def fetch_unified_data(self) -> List[Dict[str, Any]]:
        # 1. Obtener Datos Estáticos de la DB Relacional
        db_vehicles = {}
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            # Query agregada para extraer el contexto del vehículo junto con sus métricas históricas
            query = """
                    SELECT v.id, \
                           v.modelo, \
                           v.autonomia_maxima_km, \
                           v.estado_general, \
                           (SELECT c.nombre \
                            FROM entregas_historicas eh \
                                     JOIN conductores c ON eh.id_conductor = c.id \
                            WHERE eh.id_vehiculo = v.id \
                            ORDER BY eh.fecha DESC LIMIT 1) as conductor_asignado
                    FROM vehiculos v; \
                    """
            cursor.execute(query)
            for row in cursor.fetchall():
                db_vehicles[int(row['id'])] = dict(row)
            conn.close()
        except sqlite3.Error as e:
            logging.error(f"Error de base de datos en DataBridge: {e}")
            raise RuntimeError("La base de datos local no está disponible temporalmente.")

        # 2. Obtener Datos Dinámicos de la API Mock
        api_response = self.api_client.get_telemetry()
        api_flota = api_response.get("flota", [])

        unified_dataset = []
        processed_api_ids = set()

        # 3. Proceso de Fusión y Tratamiento de Casos Borde
        for telemetria in api_flota:
            # Normalización del ID (Parsing defensivo de tipos heterogéneos)
            try:
                v_id = int(telemetria["id_vehiculo"])
            except (ValueError, TypeError):
                logging.warning(f"ID de vehículo inválido recibido desde API: {telemetria.get('id_vehiculo')}")
                continue

            processed_api_ids.add(v_id)

            if v_id in db_vehicles:
                # Caso Borde Normal: Existe en ambos mundos
                base = db_vehicles[v_id].copy()
                base.update({
                    "bateria": telemetria["bateria_restante_pct"],
                    "velocidad": telemetria["velocidad_actual_kmh"],
                    "ubicacion": f"{telemetria['latitud']}, {telemetria['longitud']}",
                    "alerta": telemetria["alerta_mecanica"],
                    "estado_conexion": "En Línea"
                })
                unified_dataset.append(base)
            else:
                # Caso Borde A: Vehículo en API pero NO en DB (Alerta Crítica / Desconocido)
                logging.error(f"Alerta Crítica: Vehículo detectado en API pero no registrado en DB. ID: {v_id}")
                unified_dataset.append({
                    "id": v_id,
                    "modelo": "DESCONOCIDO / NO REGISTRADO",
                    "autonomia_maxima_km": 0.0,
                    "estado_general": "inactivo",
                    "conductor_asignado": "No Asignado",
                    "bateria": telemetria["bateria_restante_pct"],
                    "velocidad": telemetria["velocidad_actual_kmh"],
                    "ubicacion": f"{telemetria['latitud']}, {telemetria['longitud']}",
                    "alerta": f"⚠️ CRÍTICO: Sin Registro DB",
                    "estado_conexion": "Desconocido"
                })

        # Caso Borde B: Vehículo en DB pero NO en API (Apagado / Fuera de Cobertura)
        for v_id, static_data in db_vehicles.items():
            if v_id not in processed_api_ids:
                base = static_data.copy()
                base.update({
                    "bateria": 0,
                    "velocidad": 0,
                    "ubicacion": "No Disponible",
                    "alerta": "Desconectado" if base["estado_general"] == "activo" else None,
                    "estado_conexion": "Fuera de Línea"
                })
                unified_dataset.append(base)

        return unified_dataset
    