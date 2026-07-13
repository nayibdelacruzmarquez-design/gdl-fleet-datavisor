from PyQt6.QtCore import QAbstractTableModel, Qt, QModelIndex
from PyQt6.QtGui import QColor, QFont


class FleetTableModel(QAbstractTableModel):
    def __init__(self, data=None):
        super().__init__()
        self._data = data or []
        self.headers = [
            "ID Vehículo", "Modelo", "Estado Operativo", "Conductor",
            "Batería (%)", "Velocidad (km/h)", "Ubicación (GPS)", "Alertas", "Conexión"
        ]
        self.keys = [
            "id", "modelo", "estado_general", "conductor_asignado",
            "bateria", "velocidad", "ubicacion", "alerta", "estado_conexion"
        ]

    def rowCount(self, parent=QModelIndex()):
        return len(self._data)

    def columnCount(self, parent=QModelIndex()):
        return len(self.headers)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or not (0 <= index.row() < len(self._data)):
            return None

        row_data = self._data[index.row()]
        key = self.keys[index.column()]

        # Control de Renderizado de Texto Estándar
        if role == Qt.ItemDataRole.DisplayRole:
            val = row_data.get(key, "")
            if key == "alerta" and val is None:
                return "OK"
            return val

        # Reglas Avanzadas de UX / Estilización Visual
        if role == Qt.ItemDataRole.BackgroundRole:
            # Regla 1: Batería baja (< 20%) -> Fila en Tono Rojo Suave
            try:
                if int(row_data.get("bateria", 100)) < 20 and row_data.get("estado_conexion") != "Fuera de Línea":
                    return QColor("#FFD2D2")
            except ValueError:
                pass

            # Alternancia de color de fila para legibilidad corporativa
            if index.row() % 2 == 0:
                return QColor("#F8F9FA")
            return QColor("#FFFFFF")

        if role == Qt.ItemDataRole.ForegroundRole:
            # Alertas Mecánicas Críticas resaltadas en Texto Rojo
            if key == "alerta" and row_data.get("alerta") is not None:
                return QColor("#D32F2F")
            if row_data.get("estado_conexion") == "Fuera de Línea":
                return QColor("#888888")
            return QColor("#212121")

        if role == Qt.ItemDataRole.FontRole:
            if key == "alerta" and row_data.get("alerta") is not None:
                font = QFont()
                font.setBold(True)
                return font

        return None

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return self.headers[section]
        return None

    def update_data(self, new_data):
        self.beginResetModel()
        self._data = new_data
        self.endResetModel()

    def sort(self, column, order=Qt.SortOrder.AscendingOrder):
        if not self._data:
            return
        self.beginResetModel()
        key = self.keys[column]
        reverse = (order == Qt.SortOrder.DescendingOrder)

        # Función lambda de ordenamiento robusto que maneja tipos dispares
        self._data.sort(key=lambda x: (x.get(key) is None, x.get(key)), reverse=reverse)
        self.endResetModel()