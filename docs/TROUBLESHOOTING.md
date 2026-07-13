# Catálogo de Diagnóstico y Resiliencia Técnica - Data-Visor

Este documento enumera las incidencias arquitectónicas más frecuentes encontradas durante el desarrollo de la interfaz orientada a flotas masivas de EcoLogística GDL, detallando causas raíz y mitigaciones de código.

---

### 1. Congelamiento Completo de la Interfaz (GUI Freezing)
* **Síntoma**: Al presionar el botón "Actualizar", la ventana completa se muestra gris, entra en estado "(No Responde)" y el sistema operativo sugiere forzar el cierre.
* **Causa Raíz**: Las operaciones de llamada a la API REST (o base de datos masiva) se ejecutan en el hilo principal (`Main GUI Thread`), impidiendo que el bucle de eventos procese los clics del usuario o refresque la pantalla.
* **Solución**: Delegar la extracción pesada a un hilo secundario `QThread` que devuelva los datos de forma asíncrona mediante señales y ranuras (`pyqtSignal`).

#### Código Incorrecto
```python
def trigger_refresh(self):
    # Bloquea la GUI por completo si la red tarda
    data = self.data_bridge.fetch_unified_data() 
    self.model.update_data(data)
```
#### Código correcto
```Python
def trigger_refresh(self):
    self.worker = (self.data_bridge)
    self.worker.success.connect(self.on_fetch_success)
    self.worker.start() # Se ejecuta en segundo plano de forma limpia
```
### 2. Conflicto de Mutación de Tipos Primitivos (Fallo de Merge)
**Síntoma:** Pérdida masiva de filas en el dashboard o excepciones de tipo KeyError al renderizar la tabla de datos.
**Causa Raíz:** La clave relacional de los vehículos se guarda como un entero (INTEGER) en SQLite, mientras que los payloads de las APIs web externas formatean el ID como cadena de texto (string). La comparación directa 101 == "101" evalúa a False.
**Solución:** Aplicar tipado fuerte defensivo forzando el cast numérico explícito (int()) dentro del bucle de fusión de datos.

### 4. Caída Repentina de la API Externa (Crash por Falta de Conexión)
**Síntoma:** El sistema se cierra abruptamente arrojando un ConnectionError en la consola de comandos en cuanto la red experimenta fluctuaciones.
**Causa Raíz:** Ausencia de barreras de contención de errores alrededor de módulos propensos a fallos de infraestructura externa.
**Solución:** Envolver las llamadas externas en capturas de excepciones y activar una estrategia de degradación elegante (Graceful Degradation) mostrando los datos históricos cacheados localmente.

#### Código incorrecto
```Python
def run(self):
    raw_data = self.data_bridge.fetch_unified_data()
    self.success.emit(raw_data) # Si la API falla, el hilo muere sin control
```
#### Código Correcto
```Python
def run(self):
    try:
        raw_data = self.data_bridge.fetch_unified_data()
        self.success.emit(raw_data)
    except Exception as e:
        self.failure.emit(str(e)) # Captura controlada y envío a UI
```
### 5. Excepciones por Índices Fuera de Rango durante el Ordenamiento (Sorting Crash)

**Síntoma:** IndexError: list index out of range al hacer clic velozmente en las cabeceras de columnas de la grilla.
**Causa Raíz:** El método sort modifica la ordenación del arreglo subyacente de datos sin notificar a los subcomponentes visuales que los índices absolutos han cambiado de posición.
**Solución:** Envolver la lógica del ordenamiento con las llamadas obligatorias de PyQt beginResetModel() y endResetModel().

#### Código incorrecto
```Python
def sort(self, column, order):
    self._data.sort(key=lambda x: x["id"]) # La vista visual desconoce este cambio
```
#### Código Correcto
```Python
def sort(self, column, order):
    self.beginResetModel() # Congela referencias visuales de índices
    self._data.sort(key=lambda x: x["id"])
    self.endResetModel() # Actualiza y redibuja la tabla con seguridad
```
### `requirements.txt`
```text
PyQt6==6.6.1
```
# Data-Visor: Tablero de Control Estratégico - EcoLogística GDL

## Descripción del Proyecto
**Data-Visor** es una solución de software empresarial diseñada bajo el patrón arquitectónico **Modelo-Vista-Controlador (MVC)** que unifica y consolida los datos históricos de operaciones de la compañía de transporte sustentable junto con la telemetría dinámica en tiempo real (GPS, Porcentaje de Batería, Alertas Mecánicas). Resuelve el problema operativo de la fragmentación de información en las pantallas del centro de mando.

## Instrucciones de Instalación y Uso

1. **Clonar o extraer** la carpeta raíz en tu espacio local.
2. **Instalar dependencias necesarias**:
   ```bash
   pip install -r requirements.txt
   ```
3. **Ejecutar el sistema:**
El archivo principal automatiza la inicialización previa de los registros base si la base de datos no está presente en el directorio.
   ```bash
    python main.py
   ```
   
## Justificación de Decisiones Técnicas y de Diseño
**PyQt6 y QTableView:** Se seleccionó este enfoque sobre Tkinter básico debido a que QTableView implementa una arquitectura nativa de enlace a datos optimizada. La vista no almacena texto, sino que consulta directamente las posiciones del objeto heredado de QAbstractTableModel, lo cual permite procesar miles de filas con un consumo mínimo de memoria RAM sin experimentar desfases.
**Uso de QThreads:** Toda la lógica del puente de datos (DataBridge) se ejecuta aislada en un hilo de trabajo en background. Si la API simula retrasos o pérdidas de paquetes de red, el usuario corporativo puede seguir manipulando los filtros y ordenamientos de la interfaz sin interrupciones.
**Estrategia de Casos Borde:** Cuando un ID aparece reportando telemetría pero no se encuentra registrado en el inventario relacional local, el sistema no omite el registro; al contrario, genera de forma automática una fila marcada con una etiqueta de color de advertencia con prioridad máxima para evitar fallas de vehículos fantasma en ruta.

