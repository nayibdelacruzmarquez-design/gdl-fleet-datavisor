import sqlite3
import random
from datetime import datetime, timedelta

DB_PATH = "ecologistica.db"


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Habilitar claves foráneas
    cursor.execute("PRAGMA foreign_keys = ON;")

    # Crear Tablas
    cursor.execute('''
                   CREATE TABLE IF NOT EXISTS vehiculos
                   (
                       id
                       INTEGER
                       PRIMARY
                       KEY,
                       modelo
                       TEXT
                       NOT
                       NULL,
                       autonomia_maxima_km
                       REAL
                       NOT
                       NULL,
                       fecha_ultima_mantenimiento
                       TEXT
                       NOT
                       NULL,
                       estado_general
                       TEXT
                       CHECK (
                       estado_general
                       IN
                   (
                       'activo',
                       'inactivo'
                   )) NOT NULL
                       )
                   ''')

    cursor.execute('''
                   CREATE TABLE IF NOT EXISTS conductores
                   (
                       id
                       INTEGER
                       PRIMARY
                       KEY,
                       nombre
                       TEXT
                       NOT
                       NULL,
                       licencia_vigente
                       INTEGER
                       CHECK (
                       licencia_vigente
                       IN
                   (
                       0,
                       1
                   )) NOT NULL,
                       rating_promedio REAL NOT NULL
                       )
                   ''')

    cursor.execute('''
                   CREATE TABLE IF NOT EXISTS entregas_historicas
                   (
                       id_entrega
                       INTEGER
                       PRIMARY
                       KEY
                       AUTOINCREMENT,
                       id_vehiculo
                       INTEGER,
                       id_conductor
                       INTEGER,
                       fecha
                       TEXT
                       NOT
                       NULL,
                       distancia_recorrida_km
                       REAL
                       NOT
                       NULL,
                       energia_consumida_kwh
                       REAL
                       NOT
                       NULL,
                       estado_entrega
                       TEXT
                       CHECK (
                       estado_entrega
                       IN
                   (
                       'completada',
                       'fallida',
                       'retrasada'
                   )) NOT NULL,
                       FOREIGN KEY
                   (
                       id_vehiculo
                   ) REFERENCES vehiculos
                   (
                       id
                   ),
                       FOREIGN KEY
                   (
                       id_conductor
                   ) REFERENCES conductores
                   (
                       id
                   )
                       )
                   ''')

    # Población Base de Entidades Estáticas
    modelos = [("Nissan Leaf", 270), ("Renault Kangoo Z.E.", 200), ("BYD T3", 300), ("Tesla Semi Lite", 400)]
    vehiculos_data = []
    for i in range(101, 131):  # 30 Vehículos
        mod, aut = random.choice(modelos)
        mant = (datetime.now() - timedelta(days=random.randint(10, 120))).strftime('%Y-%m-%d')
        est = "activo" if random.random() > 0.1 else "inactivo"
        vehiculos_data.append((i, mod, aut, mant, est))

    cursor.executemany("INSERT OR IGNORE INTO vehiculos VALUES (?,?,?,?,?)", vehiculos_data)

    nombres = ["Roberto Palazuelos", "Sofía Mendoza", "Alejandro Gómez", "Carlos García", "Elena Rostova", "Juan Pérez",
               "María Hernández", "Luis Cárdenas"]
    conductores_data = [
        (i, random.choice(nombres) + f" {i}", 1 if random.random() > 0.05 else 0, round(random.uniform(3.5, 5.0), 2))
        for i in range(1, 21)]
    cursor.executemany("INSERT OR IGNORE INTO conductores VALUES (?,?,?,?)", conductores_data)

    # Generar 500+ Entregas Históricas Coherentes
    entregas_data = []
    base_date = datetime.now() - timedelta(days=60)
    for _ in range(550):
        v_id = random.randint(101, 130)
        c_id = random.randint(1, 20)
        # Buscar autonomía para no violar coherencia física
        cursor.execute("SELECT autonomia_maxima_km FROM vehiculos WHERE id = ?", (v_id,))
        autonomia = cursor.fetchone()[0]

        distancia = round(random.uniform(10, autonomia * 0.8), 2)
        # Consumo energético proporcional aprox 0.15 - 0.25 kWh por kilómetro
        energia = round(distancia * random.uniform(0.15, 0.25), 2)
        fecha = (base_date + timedelta(days=random.randint(0, 59), hours=random.randint(0, 23))).strftime(
            '%Y-%m-%d %H:%M:%S')
        estado = random.choices(["completada", "fallida", "retrasada"], weights=[0.85, 0.05, 0.10])[0]

        entregas_data.append((v_id, c_id, fecha, distancia, energia, estado))

    cursor.executemany('''
                       INSERT INTO entregas_historicas (id_vehiculo, id_conductor, fecha, distancia_recorrida_km,
                                                        energia_consumida_kwh, estado_entrega)
                       VALUES (?, ?, ?, ?, ?, ?)
                       ''', entregas_data)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print("Base de datos ecologistica.db inicializada y poblada con 550 registros.")