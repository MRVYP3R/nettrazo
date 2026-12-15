<div align="center">

<!-- Logo SVG embebido / visual para GitHub -->
<svg width="96" height="96" viewBox="0 0 96 96" fill="none" xmlns="http://www.w3.org/2000/svg">
  <rect x="4" y="4" width="88" height="88" rx="16" fill="#030806" stroke="#00FF88" stroke-width="3"/>
  <rect x="18" y="20" width="60" height="14" rx="2" fill="#0B2419" stroke="#00FF88" stroke-width="2"/>
  <circle cx="25" cy="27" r="2.5" fill="#00FF88"/>
  <circle cx="33" cy="27" r="2.5" fill="#00FF88"/>
  <rect x="44" y="25" width="26" height="4" rx="1" fill="#6EE7B7"/>
  <rect x="18" y="41" width="60" height="14" rx="2" fill="#0B2419" stroke="#38BDF8" stroke-width="2"/>
  <circle cx="25" cy="48" r="2.5" fill="#38BDF8"/>
  <circle cx="33" cy="48" r="2.5" fill="#38BDF8"/>
  <rect x="44" y="46" width="26" height="4" rx="1" fill="#7DD3FC"/>
  <path d="M28 55V68H48M68 55V68H48M48 68V76" stroke="#00FF88" stroke-width="2.5" stroke-linecap="round"/>
  <circle cx="48" cy="76" r="4" fill="#00FF88"/>
</svg>

# NETTRAZO // NOC MAPPER

**Trazabilidad física y lógica de infraestructura de red en un entorno ligero, rápido y 100% local.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-00ff88?style=flat-square&logo=python&logoColor=white&labelColor=030806)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-3.0%2B-38bdf8?style=flat-square&logo=flask&logoColor=white&labelColor=030806)](https://flask.palletsprojects.com/)
[![SQLite](https://img.shields.io/badge/SQLite-Local_DB-ffb000?style=flat-square&logo=sqlite&logoColor=white&labelColor=030806)](https://www.sqlite.org/)
[![License](https://img.shields.io/badge/Mode-Offline_Ready-00ff88?style=flat-square&labelColor=030806)](#)

</div>

---

## 🖥️ ¿Qué es NetTrazo?

**NetTrazo** es una aplicación web enfocada en operaciones de red (**NOC / SysAdmin / Infraestructura**) diseñada para reemplazar hojas de cálculo dispersas y diagramas desactualizados. Permite documentar, auditar y trazar conexiones físicas y lógicas desde la acometida del **ISP** hasta el puerto final de cada dispositivo en el **Rack 19"**.

```text
 _   _ _____ _____ _____ ____      _     _____ ___  
| \ | | ____|_   _|_   _|  _ \    / \   |__  // _ \ 
|  \| |  _|   | |   | | | |_) |  / _ \    / /| | | |
| |\  | |___  | |   | | |  _ <  / ___ \  / /_| |_| |
|_| \_|_____| |_|   |_| |_| \_\/_/   \_\/____|\___/ 
[ SYS.NETOPS // PHYSICAL & LOGICAL INFRASTRUCTURE MAPPER ]
```

---

## ✨ Características Principales (Vista Visual)

### 1. 🗄️ Canvas Visual de Rack 19" (EIA-310)
Representación interactiva de los gabinetes **MDF / IDF** con unidades 1U colapsables, estado de ocupación por chasis y diferenciación por tipo de puerto (**PoE ⚡**, **RJ45**, **Fibra SFP 🔆**, **WAN1/WAN2**).

```text
+---------------------------------------------------------------------------------+
| CABINET // 19" EIA-310 — SEDE CENTRAL - MDF PRINCIPAL                           |
+---------------------------------------------------------------------------------+
| [WAN1] [ISP] ISP-FIBRA-01          203.0.113.2 -> FW-EDGE-01 (WAN1)    ● WAN UP |
| [1U]   [FIREWALL] FW-EDGE-01       10.0.1.1    | Puertos: 8 (2/8 en uso)        |
|        [WAN1:ISP] [WAN2:libre] [P03:SW-CORE] [P04:libre] ...                    |
| [1U]   [SWITCH] SW-CORE-24P        10.0.1.2    | PoE: 16p | Std: 8p (6/24)      |
|        [01⚡:AP-LOBBY] [02⚡:CAM-01] [03:SRV-DC01] [04:libre] ...               |
| [1U]   [PATCH PANEL] PP-A          Ocupados: 4/24 | Libres: 20                  |
|        [01:CAM-01 -> SW-CORE:P02] [02:PC-01 -> SW-CORE:P05] [03:libre] ...      |
+---------------------------------------------------------------------------------+
```

---

### 2. 🔍 Trazado Físico Extremo a Extremo (`[TRAZAR]`) y Buscador `grep`
Localiza cualquier equipo por **hostname, IP, MAC, VLAN (`v20`), fibra (`sfp`) o puertos `libre`**. Al pulsar **`[TRAZAR]`** en cualquier nodo del árbol, NetTrazo ilumina en el rack cada salto físico que recorre el cableado.

```text
[grep // TRAZADOR]: cam-01                              -> 2 coincidencia(s) en rack
[TRAZADO FÍSICO]: CAM-EXT-01 → PP-A:P01 → SW-CORE-24P:P02 → FW-EDGE-01:P03

  [PP-A : P01]  =========>  [SW-CORE-24P : P02⚡]  =========>  [FW-EDGE-01 : P03]
   (Remate)                    (Switch Acceso)                    (Gateway)
```

---

### 3. 🌳 Topología Lógica Jerárquica (Árbol de Enlaces)
Genera automáticamente la jerarquía de dependencias desde el proveedor de internet hasta los dispositivos finales, mostrando interfaces WAN, puertos locales (`⇄`), VLAN asignada y rutas de salto.

```text
├── [ISP] ISP-FIBRA-01 (IFACE: wan1 | 203.0.113.2)
│   └── [Firewall] FW-EDGE-01 (10.0.1.1 | VLAN 10 | puerto WAN1)
│       └── [Switch] SW-CORE-24P (10.0.1.2 | VLAN 10 | puerto P03 ⇄ local P24)
│           ├── [Servidor] SRV-APP-01 (10.0.10.10 | VLAN 10 | puerto P03)
│           ├── [Access Point] AP-OFICINAS-01 (10.0.30.11 | VLAN 30 | puerto P01)
│           └── [Cámara] CAM-ACCESO-01 (10.0.40.21 | VLAN 40 | puerto P02)
```

---

### 4. ⚙️ Catálogo de VLANs y Auto-Asignación Inteligente
Define las VLANs del site por rol lógico o tipo de dispositivo (`Infraestructura`, `Cámara`, `Teléfono IP`, `Invitados`) junto con su segmento CIDR. Al crear un nuevo nodo:
* Asigna automáticamente la **VLAN ID** correspondiente al tipo de equipo.
* Sugiere la **siguiente dirección IP libre** dentro del rango sin colisiones.
* Habilita chips de filtrado rápido (`V10 · Infraestructura`, `V40 · Cámara`) sobre todo el rack.

```text
[FILTRO VLAN]:  [V10 · Infraestructura]  [V20 · Usuarios]  [V30 · Wi-Fi]  [V40 · CCTV]

Tipo seleccionado: [ Cámara ▼ ]  ──►  VLAN Auto: 40  |  IP Libre sugerida: 10.0.40.22
```

---

### 5. ⚡ Clonación Rápida de Nodos (`[CLONAR]`) y Plantillas de Site
Ideal para despliegues repetitivos en campo (cámaras, teléfonos IP, APs o sucursales nuevas):
* **Clonar Nodo:** incrementa automáticamente el correlativo del nombre (`CAM-01` ➔ `CAM-02`), calcula la siguiente IP libre y selecciona el siguiente puerto disponible en el patch panel y en el switch.
* **Clonar Site:** replica la estructura completa de VLANs y Patch Panels de una sede existente hacia un nuevo IDF o sucursal.

```text
Nodo Origen:  CAM-01  | IP: 10.0.40.21 | PP-A: Puerto 01 | SW-CORE: Puerto 02
     │
     ▼  [CLONAR]
Borrador:     CAM-02  | IP: 10.0.40.22 | PP-A: Puerto 02 | SW-CORE: Puerto 03
```

---

### 6. 🌐 Gestión de Segmentos L3 (Subredes) y Redes Wi-Fi (SSIDs)
* **Subredes Capa 3:** calcula automáticamente máscara, gateway, rango útil, porcentaje de ocupación por hosts registrados y próxima IP disponible.
* **Inventario Wi-Fi:** documenta los SSIDs del site, banda (`2.4 / 5 / 6 GHz`), VLAN asociada, tipo de seguridad (`WPA2/WPA3`, `802.1X`, `Portal Cautivo`) y alcance de APs.

```text
SUBRED: 10.0.40.0/24 [CCTV] (VLAN 40)        Ocupadas: 12/254 (5%) | Libre: 10.0.40.23
[██░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░]   GW: 10.0.40.1 | Rango: 10.0.40.1 — 10.0.40.254

SSID: Corp_WiFi       | Banda: Dual 2.4/5GHz | VLAN: V30 | Seguridad: WPA2/WPA3-PSK
SSID: Guest_Portal    | Banda: 2.4 GHz       | VLAN: V90 | Seguridad: Portal Cautivo
```

---

### 7. 🛡️ Validaciones de Integridad, Exportación y Respaldo
* **Prevención de conflictos:** bloquea IPs duplicadas dentro del mismo site, puertos ocupados en switches/firewalls/patch panels, reducción de puertos por debajo de los ya cableados y bucles en la topología.
* **Exportación e Impresión:** descarga del inventario completo del site en **CSV** y vista optimizada para **Hoja de Rack imprimible**.
* **Backup & Restore:** descarga y restauración validada de la base de datos SQLite (`.db`) desde la barra superior, además de bloqueo opcional por **PIN**.
* **Temas NOC:** `NOC Matrix`, `Cyber Blue`, `Amber CRT` y `Crimson`.

---

## 🚀 Instalación y Ejecución Local

### 1. Clonar el repositorio e instalar dependencias
```bash
git clone https://github.com/TU_USUARIO/nettrazo.git
cd nettrazo
python -m venv .venv
source .venv/bin/activate  # En Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Iniciar el servidor
```bash
python run.py
```
Abre tu navegador en **`http://127.0.0.1:5000`**. La base de datos SQLite se inicializará automáticamente en el primer arranque.

---

## ⚙️ Variables de Entorno (Opcionales)

| Variable | Descripción | Valor por defecto |
| :--- | :--- | :--- |
| `NETTRAZO_DB` | Ruta del archivo de base de datos SQLite | `nettrazo.db` |
| `NETTRAZO_PIN` | PIN numérico/alfanumérico para proteger modificaciones | *(desactivado)* |
| `NETTRAZO_SECRET` | Clave secreta de sesión de Flask | `nettrazo-local-key-2026` |

Ejemplo ejecutando con PIN de seguridad activo:
```bash
NETTRAZO_PIN=1234 python run.py
```

---

## 📁 Estructura del Proyecto

```text
nettrazo/
├── app/
│   ├── __init__.py        # Fábrica de la aplicación Flask y configuración
│   ├── controllers.py     # Rutas, trazado físico, exportación CSV, backup y PIN
│   ├── models.py          # Esquema SQLite, validaciones L2/L3 y clonación de nodos
│   ├── static/
│   │   └── style.css      # Interfaz estilo terminal NOC y temas visuales
│   └── templates/
│       ├── base.html      # Layout principal, selector de temas y backup/restore
│       ├── sites.html     # Dashboard global de sedes / MDFs
│       ├── site.html      # Rack visual 19", filtros VLAN, modales y árbol lógico
│       └── port.html      # Detalle, reserva y enlace por puerto físico
├── .gitignore
├── requirements.txt
└── run.py                 # Punto de entrada de la aplicación
```