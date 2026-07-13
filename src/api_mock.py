import random
from datetime import datetime


class TelemetryAPIMock:
    def __init__(self):
        self.fail_simulation_mode = False

    def toggle_fault(self, status: bool):
        self.fail_simulation_mode = status

    def get_telemetry(self):
        if self.fail_simulation_mode:
            raise ConnectionError("Timeout al conectar con https://api.ecologistica-gdl.mock/telemetry")

        flota = []
        # Simular telemetría para vehículos id 101 al 135 (introduciendo deliberadamente IDs huérfanos)
        for v_id in range(101, 133):
            # Introducción de alertas aleatorias
            alerta = random.choices([None, "Presión de Llantas", "Sobrecalentamiento Inversor", "Fallo de Carga"],
                                    weights=[0.85, 0.07, 0.05, 0.03])[0]

            flota.append({
                "id_vehiculo": str(v_id) if random.random() > 0.5 else v_id,  # Claves dispares (str e int)
                "latitud": round(20.6597 + random.uniform(-0.1, 0.1), 4),
                "longitud": round(-103.3496 + random.uniform(-0.1, 0.1), 4),
                "bateria_restante_pct": random.randint(12, 100),  # Permite caer por debajo del 20%
                "velocidad_actual_kmh": random.randint(0, 85),
                "proxima_entrega_id": random.randint(5000, 9999),
                "alerta_mecanica": alerta
            })

        return {
            "timestamp": datetime.now().isoformat(),
            "flota": flota
        }