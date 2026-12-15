# 🌐 NetTrazo // NOC Mapper

> **Physical & Logical Network Infrastructure Mapper**  
> Herramienta ligera de documentación y mapeo físico-lógico para Racks 19" (MDF/IDF), Patch Panels, matriz PoE, segmentación VLAN, subredes L3 y topología de red.

---

## 📸 Vista General de la Plataforma

### 1. Canvas Visual de Rack 19" (MDF / IDF) y Trazado Físico
![NetTrazo Rack Canvas](docs/rack_canvas.png)
*Dashboard interactivo en tiempo real con elevación de gabinete EIA-310, puertos PoE activos, tagueo de VLANs y trazado de rutas.*

---

## 🚀 Características Clave

### 📡 1. Elevación Visual de Gabinete 19" (EIA-310)
- Representación realista de unidades de rack (1U) para **ISP, Routers, Firewalls, Switches y Patch Panels**.
- Matriz de puertos con estado visual (**activo / libre**), colores según el tipo de equipo e indicadores LED de actividad.
- Distinción física entre puertos RJ45 estándar, **PoE** (⚡) y puertos de **Fibra Óptica SFP/SFP+** (🔆).

### ⚡ 2. Trazador de Ruta Física (End-to-End)
- Con el botón `[TRAZAR]`, la aplicación calcula e ilumina inmediatamente toda la ruta que recorre un cable en el rack.
- Muestra el salto exacto: **`Equipo Origen → Patch Panel:Puerto → Switch/Router:Puerto`**.
- Resalta visualmente solo los puertos involucrados en el rack para agilizar tareas de ponchado y diagnóstico en campo.

### 📋 3. Clonación Rápida de Nodos (`[CLONAR]`)
![Clonación de Dispositivos](docs/node_clone.png)
- Permite replicar dispositivos repetitivos (como cámaras IP, teléfonos VoIP, access points o PCs) con un solo clic.
- **Cálculo automático:** Incrementa el hostname correlativo (`CAM-01` → `CAM-02`), sugiere la siguiente IP libre en la subred y localiza el siguiente puerto disponible en el Patch Panel y Switch de destino.

### ⚙ 4. Catálogo y Filtro Dinámico de VLANs
![Filtro de VLANs](docs/vlan_filter.png)
- Matriz de reglas de VLAN por tipo de dispositivo con sugerencias de roles (`Infraestructura`, `Cámaras`, `Gestión`, `IoT`, `Invitados`).
- Filtro interactivo rápido (`[FILTRO VLAN]`): resalta al instante solo los puertos y nodos asociados a una VLAN específica.

### 🌐 5. Segmentación L3 y Gestión de Redes Wi-Fi (SSIDs)
![Subredes y Wi-Fi](docs/subnets_wifi.png)
- Reporte de ocupación de subredes CIDR con porcentaje de uso, gateways y cálculo de la siguiente IP disponible.
- Mapeo de redes inalámbricas por banda (`2.4 / 5 / 6 GHz`), seguridad (`WPA2/WPA3`, `802.1X`, `Portal Cautivo`) y VLAN asociada.

---

## 🛠 Arquitectura y Tecnologías

- **Backend:** Python 3 + Flask (Estructura modularizada con Blueprints, Controllers y Models).
- **Base de Datos:** SQLite 3 con integridad referencial (`ON DELETE CASCADE / SET NULL`).
- **Frontend:** HTML5, CSS3 nativo (Temas visuales: `NOC Matrix`, `Cyber Blue`, `Amber CRT`, `Crimson`) y JavaScript nativo sin dependencias externas.
- **Herramientas del sistema:** Exportación completa de inventario a CSV, vista de impresión de Hoja de Rack, sistema de respaldo/restauración de base de datos (`.db`) y bloqueo opcional por PIN.

---

## 💻 Instalación y Uso Local

### 1. Clonar el repositorio
```bash
git clone https://github.com/TU_USUARIO/nettrazo.git
cd nettrazo
```

### 2. Crear y activar entorno virtual
```bash
python -m venv .venv

# En Windows:
.venv\Scripts\activate

# En Linux/macOS:
source .venv/bin/activate
```

### 3. Instalar dependencias
```bash
pip install -r requirements.txt
```

### 4. Configurar variables de entorno (opcional)
Puedes definir las siguientes variables para producción o seguridad:
- `NETTRAZO_DB`: Ruta de la base de datos SQLite (por defecto `nettrazo.db`).
- `NETTRAZO_PIN`: PIN de administración opcional para bloquear modificaciones.
- `NETTRAZO_SECRET`: Clave secreta de Flask para sesiones.

### 5. Iniciar la aplicación
```bash
python run.py
```
Abre en tu navegador: **`http://127.0.0.1:5000`**

---

## 📂 Estructura del Proyecto

```text
nettrazo/
├── app/
│   ├── __init__.py          # Fábrica de Flask e inicialización
│   ├── controllers.py       # Rutas Flask y lógica de negocio
│   ├── models.py            # Esquema SQLite, consultas y lógica de red
│   ├── static/
│   │   └── style.css        # Estilos nativos (Matrix, Cyber, Amber, Crimson)
│   └── templates/
│       ├── base.html        # Plantilla base y menú de navegación
│       ├── sites.html       # Dashboard principal de sedes
│       ├── site.html        # Elevación de Rack y Árbol lógico
│       └── port.html        # Gestión de puertos y enlaces
├── docs/                    # Capturas de pantalla para documentación
├── run.py                   # Punto de entrada de la app
├── .gitignore               # Exclusión de base de datos y entorno virtual
├── requirements.txt         # Dependencias del proyecto
└── README.md                # Documentación del sistema
```

---

## 🔒 Licencia
Este proyecto es de código abierto y está disponible bajo la licencia MIT.