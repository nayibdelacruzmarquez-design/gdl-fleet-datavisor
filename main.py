import sys
import os
from PyQt6.QtWidgets import QApplication
from src.db_seed import init_db
from src.api_mock import TelemetryAPIMock
from src.data_bridge import DataBridge
from src.models import FleetTableModel
from src.views import FleetDashboardView
from src.controllers import FleetController


def main():
    # Asegurar existencia de Base de Datos
    if not os.path.exists("ecologistica.db"):
        print("Base de datos no encontrada. Ejecutando seeding inicial...")
        init_db()

    app = QApplication(sys.argv)

    # Instanciación del Ecosistema del Sistema (Patrón MVC + Capa de Servicios)
    api_mock_client = TelemetryAPIMock()

    # -> Descomentar la siguiente línea para forzar simulación de desconexión y probar la resiliencia
    # api_mock_client.toggle_fault(True)

    bridge = DataBridge(db_path="ecologistica.db", api_client=api_mock_client)

    model = FleetTableModel()
    view = FleetDashboardView()
    controller = FleetController(data_bridge=bridge, model=model, view=view)

    view.set_model(model)
    view.show()

    # Carga automática e inicial de datos sin bloquear el hilo principal
    controller.trigger_refresh()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()