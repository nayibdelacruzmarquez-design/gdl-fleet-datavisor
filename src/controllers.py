from PyQt6.QtCore import QThread, pyqtSignal, QObject
from src.data_bridge import DataBridge


class DataFetchWorker(QThread):
    """Hilo secundario dedicado a la extracción y merge asíncrono de datos."""
    success = pyqtSignal(list)
    failure = pyqtSignal(str)

    def __init__(self, data_bridge: DataBridge):
        super().__init__()
        self.data_bridge = data_bridge

    def run(self):
        try:
            raw_data = self.data_bridge.fetch_unified_data()
            self.success.emit(raw_data)
        except Exception as e:
            self.failure.emit(str(e))


class FleetController(QObject):
    def __init__(self, data_bridge: DataBridge, model, view):
        super().__init__()
        self.data_bridge = data_bridge
        self.model = model
        self.view = view
        self.full_dataset = []

        # Conectar señales del Layout Frontend
        self.view.btn_refresh.clicked.connect(self.trigger_refresh)
        self.view.filter_input.textChanged.connect(self.apply_filter)
        self.view.combo_filter.currentTextChanged.connect(self.apply_filter)

    def trigger_refresh(self):
        self.view.set_connection_status("Cargando...", "orange")
        self.worker = DataFetchWorker(self.data_bridge)
        self.worker.success.connect(self.on_fetch_success)
        self.worker.failure.connect(self.on_fetch_failure)
        self.worker.start()

    def on_fetch_success(self, data):
        self.full_dataset = data
        self.apply_filter()
        self.view.set_connection_status("Conectado", "green")
        self.view.update_status_bar(data)

    def on_fetch_failure(self, error_msg):
        self.view.set_connection_status("Desconectado", "red")
        self.view.show_friendly_error(f"Fallo de Sincronización: {error_msg}")
        # Muestra la última data en caché local disponible si la API cae
        if self.full_dataset:
            for item in self.full_dataset:
                item["estado_conexion"] = "Histórico Local"
            self.apply_filter()

    def apply_filter(self):
        search_term = self.view.filter_input.text().lower()
        filter_type = self.view.combo_filter.currentText()

        filtered_list = []
        for row in self.full_dataset:
            # Reglas de negocio del filtrado dinámico
            match_search = (search_term in str(row["id"]) or search_term in row["modelo"].lower()
                            or search_term in str(row["conductor_assigned"] if "conductor_assigned" in row else ""))

            match_condition = True
            if filter_type == "Batería < 20%":
                match_condition = isinstance(row["bateria"], int) and row["bateria"] < 20
            elif filter_type == "Alertas Activas":
                match_condition = row["alerta"] is not None and row["alerta"] not in ["OK", "Desconectado"]

            if match_search and match_condition:
                filtered_list.append(row)

        self.model.update_data(filtered_list)