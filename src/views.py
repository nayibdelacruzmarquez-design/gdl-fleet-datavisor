import csv
from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QLabel, QPushButton, QLineEdit, QComboBox,
                             QTableView, QStatusBar, QMessageBox, QHeaderView)
from PyQt6.QtCore import Qt
from src.models import FleetTableModel


class FleetDashboardView(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Data-Visor: Tablero Estratégico EcoLogística GDL")
        self.resize(1100, 700)
        self.apply_corporate_styles()

        # Widget Central
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QVBoxLayout(main_widget)

        # 1. ZONA SUPERIOR: Header & Controles Globales
        header_layout = QHBoxLayout()
        self.title_label = QLabel("🚚 EcoLogística GDL - Control en Tiempo Real")
        self.title_label.setObjectName("TitleLabel")

        self.status_led = QLabel("🟢 Conectado")
        self.status_led.setObjectName("StatusLED")

        self.filter_input = QLineEdit()
        self.filter_input.setPlaceholderText("🔍 Buscar por ID, Modelo o Conductor...")
        self.filter_input.setFixedWidth(280)

        self.combo_filter = QComboBox()
        self.combo_filter.addItems(["Todos los Vehículos", "Batería < 20%", "Alertas Activas"])

        self.btn_refresh = QPushButton("🔄 Actualizar")
        self.btn_export = QPushButton("📥 Exportar CSV")
        self.btn_export.clicked.connect(self.export_to_csv)

        header_layout.addWidget(self.title_label)
        header_layout.addStretch()
        header_layout.addWidget(self.filter_input)
        header_layout.addWidget(self.combo_filter)
        header_layout.addWidget(self.btn_refresh)
        header_layout.addWidget(self.btn_export)
        header_layout.addWidget(self.status_led)
        main_layout.addLayout(header_layout)

        # 2. ZONA CENTRAL: Núcleo de Rendimiento de Datos (Tabla)
        self.table_view = QTableView()
        self.table_view.setSortingEnabled(True)
        self.table_view.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table_view.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        main_layout.addWidget(self.table_view, stretch=7)

        # 3. ZONA INFERIOR: Footer Estadístico
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Carga inicial completada con éxito.")

    def set_model(self, model: FleetTableModel):
        self.table_view.setModel(model)

    def set_connection_status(self, text: str, color: str):
        symbol = "🔴" if color == "red" else "🟡" if color == "orange" else "🟢"
        self.status_led.setText(f"{symbol} {text}")
        style = f"font-weight: bold; color: {color}; padding: 5px; border: 1px solid {color}; border-radius: 4px;"
        self.status_led.setStyleSheet(style)

    def update_status_bar(self, data):
        totales = len(data)
        alertas = sum(1 for x in data if x.get("alerta") is not None and x.get("alerta") not in ["OK", "Desconectado"])
        activos = sum(1 for x in data if x.get("estado_general") == "activo")
        self.status_bar.showMessage(
            f"Vehículos Totales: {totales} | Activos en DB: {activos} | ⚠️ Alertas Críticas Detectadas: {alertas}")

    def show_friendly_error(self, msg: str):
        QMessageBox.warning(self, "Incidencia de Conectividad", msg)

    def export_to_csv(self):
        model = self.table_view.model()
        if not model or model.rowCount() == 0:
            return

        try:
            with open("reporte_flota.csv", mode="w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(model.headers)
                for row in range(model.rowCount()):
                    row_data = [model.data(model.index(row, col), Qt.ItemDataRole.DisplayRole) for col in
                                range(model.columnCount())]
                    writer.writerow(row_data)
            QMessageBox.information(self, "Exportación", "Reporte consolidado 'reporte_flota.csv' generado con éxito.")
        except IOError as e:
            self.show_friendly_error(f"Imposible escribir archivo CSV: {e}")

    def apply_corporate_styles(self):
        self.setStyleSheet("""
            QMainWindow { background-color: #F4F6F9; }
            #TitleLabel { font-size: 18px; font-weight: bold; color: #1E293B; }
            QPushButton { 
                background-color: #0284C7; color: white; border-radius: 4px; 
                padding: 6px 12px; font-weight: bold; border: none;
            }
            QPushButton:hover { background-color: #0369A1; }
            QPushButton:pressed { background-color: #0C4A6E; }
            QLineEdit, QComboBox { 
                border: 1px solid #CBD5E1; border-radius: 4px; padding: 5px; background: white;
            }
            QTableView { 
                background-color: white; border: 1px solid #E2E8F0; 
                gridline-color: #E2E8F0; selection-background-color: #BAE6FD;
            }
            QHeaderView::section { 
                background-color: #0F172A; color: white; padding: 6px; font-weight: bold; 
            }
        """)