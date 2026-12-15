"""MODELO: datos y reglas de la red."""
import ipaddress
import re
import sqlite3

from flask import current_app, g

TIPOS = ["ISP", "Router", "Firewall", "Switch", "Access Point", "Servidor",
         "PC", "Impresora", "Cámara", "Teléfono IP", "Biométrico", "Otro"]

VLAN_SUGERENCIAS = [
    "Infraestructura", "Gestión / Mgmt", "Administrativa",
    "Invitados", "Nativa", "DMZ", "VoIP / Voz", "Biomédica / IoT"
] + TIPOS

COLORES = dict(zip(TIPOS, ["#0e6655", "#b03a2e", "#a04000", "#1f4e79", "#00796b", "#4a235a",
                           "#1565c0", "#6d4c41", "#c2185b", "#2e7d32", "#7b6000", "#59636e"]))

ICONOS_SVG = {
    "ISP": '<svg class="dev-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg>',
    "Router": '<svg class="dev-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="2" y="13" width="20" height="7" rx="2"/><path d="M6 13V7m6 6V5m6 8V7M6 16.5h.01M10 16.5h.01M14 16.5h4"/></svg>',
    "Firewall": '<svg class="dev-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M8 11h8M12 7v8"/></svg>',
    "Switch": '<svg class="dev-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="2" y="7" width="20" height="10" rx="2"/><path d="M6 11v2m4-2v2m4-2v2m4-2v2"/></svg>',
    "Access Point": '<svg class="dev-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M5 12.55a11 11 0 0 1 14.08 0M1.42 9a16 16 0 0 1 21.16 0M8.53 16.11a6 6 0 0 1 6.95 0"/><circle cx="12" cy="20" r="1.5" fill="currentColor"/></svg>',
    "Servidor": '<svg class="dev-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="18" height="7" rx="1"/><rect x="3" y="14" width="18" height="7" rx="1"/><path d="M7 6.5h.01M7 17.5h.01M11 6.5h6M11 17.5h6"/></svg>',
    "PC": '<svg class="dev-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="2" y="3" width="20" height="14" rx="2"/><path d="M8 21h8m-4-4v4"/></svg>',
    "Impresora": '<svg class="dev-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M6 9V2h12v7"/><path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/><rect x="6" y="14" width="12" height="8"/></svg>',
    "Cámara": '<svg class="dev-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M23 7l-7 5 7 5V7z"/><rect x="1" y="5" width="15" height="14" rx="2"/></svg>',
    "Teléfono IP": '<svg class="dev-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.127.96.361 1.903.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.907.339 1.85.573 2.81.7A2 2 0 0 1 22 16.92z"/></svg>',
    "Biométrico": '<svg class="dev-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 10a2 2 0 0 0-2 2c0 1.02-.1 2.51-.26 4M14 13.12c0 2.38 0 6.38-1 8.88M17.29 21.02c.12-.6.43-2.3.5-3.02M2 12a10 10 0 0 1 18-6M2 16h.01M21.8 16c.2-2 .131-5.354 0-6M5 19.5C5.5 18 6 15 6 12a6 6 0 0 1 .34-2M8.65 22c.21-.66.45-1.32.57-2M9 6.8a6 6 0 0 1 9 5.2v2"/></svg>',
    "Otro": '<svg class="dev-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="4" y="4" width="16" height="16" rx="2"/><circle cx="12" cy="12" r="3"/></svg>',
    "Panel": '<svg class="dev-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="2" y="6" width="20" height="12" rx="1"/><circle cx="6" cy="10" r="1" fill="currentColor"/><circle cx="10" cy="10" r="1" fill="currentColor"/><circle cx="14" cy="10" r="1" fill="currentColor"/><circle cx="18" cy="10" r="1" fill="currentColor"/><circle cx="6" cy="14" r="1" fill="currentColor"/><circle cx="10" cy="14" r="1" fill="currentColor"/><circle cx="14" cy="14" r="1" fill="currentColor"/><circle cx="18" cy="14" r="1" fill="currentColor"/></svg>',
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS sites(
  id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, location TEXT);
CREATE TABLE IF NOT EXISTS site_vlans(
  site_id INTEGER NOT NULL REFERENCES sites ON DELETE CASCADE,
  device_type TEXT NOT NULL,
  vlan INTEGER,
  segment TEXT,
  PRIMARY KEY(site_id, device_type));
CREATE TABLE IF NOT EXISTS site_ssids(
  id INTEGER PRIMARY KEY,
  site_id INTEGER NOT NULL REFERENCES sites ON DELETE CASCADE,
  ssid TEXT NOT NULL,
  band TEXT DEFAULT 'Dual 2.4/5GHz',
  vlan INTEGER,
  security TEXT DEFAULT 'WPA2/WPA3',
  ap_scope TEXT,
  notes TEXT,
  UNIQUE(site_id, ssid));
CREATE TABLE IF NOT EXISTS site_subnets(
  id INTEGER PRIMARY KEY,
  site_id INTEGER NOT NULL REFERENCES sites ON DELETE CASCADE,
  name TEXT NOT NULL,
  cidr TEXT NOT NULL,
  vlan INTEGER,
  gateway TEXT,
  notes TEXT,
  UNIQUE(site_id, cidr));
CREATE TABLE IF NOT EXISTS panels(
  id INTEGER PRIMARY KEY,
  site_id INTEGER NOT NULL REFERENCES sites ON DELETE CASCADE,
  name TEXT NOT NULL, ports INTEGER NOT NULL, UNIQUE(site_id, name));
CREATE TABLE IF NOT EXISTS nodes(
  id INTEGER PRIMARY KEY,
  site_id INTEGER NOT NULL REFERENCES sites ON DELETE CASCADE,
  name TEXT NOT NULL, type TEXT NOT NULL, device_model TEXT,
  ip TEXT, mac TEXT, vlan INTEGER,
  location TEXT, notes TEXT, wan_iface TEXT,
  panel_id INTEGER REFERENCES panels ON DELETE SET NULL, panel_port INTEGER,
  parent_id INTEGER REFERENCES nodes ON DELETE SET NULL, switch_port TEXT, local_port INTEGER,
  poe_ports INTEGER, nopoe_ports INTEGER, fw_ports INTEGER,
  router_ports INTEGER, router_sfp_ports INTEGER,
  UNIQUE(panel_id, panel_port), UNIQUE(parent_id, switch_port));
CREATE TABLE IF NOT EXISTS port_cfg(
  kind TEXT, owner_id INTEGER, port INTEGER, vlan INTEGER, segment TEXT, label TEXT,
  PRIMARY KEY(kind, owner_id, port));
CREATE TRIGGER IF NOT EXISTS del_panel AFTER DELETE ON panels BEGIN
  DELETE FROM port_cfg WHERE kind='panel' AND owner_id=old.id; END;
CREATE TRIGGER IF NOT EXISTS del_node AFTER DELETE ON nodes BEGIN
  DELETE FROM port_cfg WHERE kind='switch' AND owner_id=old.id;
  DELETE FROM port_cfg WHERE kind='firewall' AND owner_id=old.id;
  DELETE FROM port_cfg WHERE kind='router' AND owner_id=old.id; END;
"""


def init_db(path):
    con = sqlite3.connect(path)
    con.executescript(SCHEMA)
    cols = {r[1] for r in con.execute("PRAGMA table_info(nodes)")}
    migrations = {
        "poe_ports": "INTEGER",
        "nopoe_ports": "INTEGER",
        "fw_ports": "INTEGER",
        "router_ports": "INTEGER",
        "router_sfp_ports": "INTEGER",
        "device_model": "TEXT",
        "wan_iface": "TEXT",
        "local_port": "INTEGER",
    }
    for col, ctype in migrations.items():
        if col not in cols:
            con.execute(f"ALTER TABLE nodes ADD COLUMN {col} {ctype}")

    port_cols = {r[1] for r in con.execute("PRAGMA table_info(port_cfg)")}
    if "label" not in port_cols:
        con.execute("ALTER TABLE port_cfg ADD COLUMN label TEXT")
    con.close()


def db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DB"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_=None):
    con = g.pop("db", None)
    if con:
        con.close()


def query(sql, *args):
    return db().execute(sql, args).fetchall()


def execute(sql, *args):
    with db():
        return db().execute(sql, args).lastrowid


def get(table, row_id):
    rows = query(f"SELECT * FROM {table} WHERE id=?", row_id)
    return rows[0] if rows else None


def parse_int(valor, campo):
    if valor is None or valor == "":
        return None
    try:
        return int(valor)
    except ValueError:
        raise ValueError(f"El campo '{campo}' debe ser un número entero.")


def normalizar_mac(mac):
    if not mac:
        return None
    limpia = re.sub(r"[^0-9a-fA-F]", "", mac)
    if len(limpia) != 12:
        raise ValueError("La MAC debe tener 12 dígitos hexadecimales (ej. AA:BB:CC:11:22:33).")
    return ":".join(limpia[i:i+2].upper() for i in range(0, 12, 2))


def sugerir_ip_libre(segment_cidr, used_ips):
    try:
        net = ipaddress.ip_network(segment_cidr, strict=False)
    except ValueError:
        return None
    for idx, host in enumerate(net.hosts()):
        if idx > 1024:
            break
        s = str(host)
        if s not in used_ips:
            return s
    return None


def siguiente_nombre_correlativo(nombre_base, nombres_existentes):
    """Genera el siguiente nombre libre incrementando el sufijo numérico (ej. CAM-01 -> CAM-02)."""
    existentes = {n.lower() for n in nombres_existentes}
    m = re.match(r"^(.*?)(\d+)$", nombre_base.strip())
    if m:
        prefijo, num_str = m.group(1), m.group(2)
        ancho = len(num_str)
        num = int(num_str) + 1
        while True:
            candidato = f"{prefijo}{str(num).zfill(ancho)}"
            if candidato.lower() not in existentes:
                return candidato
            num += 1
    idx = 2
    while True:
        candidato = f"{nombre_base.strip()}-{idx}"
        if candidato.lower() not in existentes:
            return candidato
        idx += 1


def construir_draft_clon_nodo(site_id, src_node_id):
    """Prepara un diccionario listo para prellenar el modal con los datos clonados de un nodo existente."""
    src = get("nodes", src_node_id)
    if not src or src["site_id"] != site_id:
        return None

    all_nodes = query("SELECT * FROM nodes WHERE site_id=?", site_id)
    nombres = [n["name"] for n in all_nodes]
    used_ips = {n["ip"] for n in all_nodes if n["ip"]}

    nuevo_nombre = siguiente_nombre_correlativo(src["name"], nombres)

    # Siguiente IP libre en la subred correspondiente o consecutiva a la IP origen
    nueva_ip = None
    if src["ip"]:
        try:
            ip_obj = ipaddress.ip_address(src["ip"])
            for offset in range(1, 250):
                cand = str(ip_obj + offset)
                if cand not in used_ips:
                    nueva_ip = cand
                    break
        except ValueError:
            pass
    if not nueva_ip:
        vlan_map = get_site_vlans(site_id)
        if src["type"] in vlan_map and vlan_map[src["type"]]["next_ip"]:
            nueva_ip = vlan_map[src["type"]]["next_ip"]

    # Siguiente puerto libre en el patch panel (si usaba panel)
    nuevo_panel_port = None
    if src["panel_id"]:
        panel = get("panels", src["panel_id"])
        if panel:
            ocupados_panel = {
                n["panel_port"] for n in all_nodes
                if n["panel_id"] == src["panel_id"] and n["panel_port"]
            }
            inicio = (src["panel_port"] or 0) + 1
            for p in list(range(inicio, panel["ports"] + 1)) + list(range(1, inicio)):
                if p not in ocupados_panel:
                    nuevo_panel_port = p
                    break

    # Siguiente puerto libre en el equipo padre (si estaba conectado a uno)
    nuevo_switch_port = None
    if src["parent_id"]:
        padre = get("nodes", src["parent_id"])
        cap = capacidad_puertos_nodo(padre) if padre else 0
        ocupados_padre = {
            num_puerto(n["switch_port"]) for n in all_nodes
            if n["parent_id"] == src["parent_id"] and num_puerto(n["switch_port"])
        }
        for n in all_nodes:
            if n["id"] == src["parent_id"] and n["local_port"]:
                ocupados_padre.add(n["local_port"])
        total_scan = cap if cap > 0 else 48
        inicio_sw = (num_puerto(src["switch_port"]) or 0) + 1
        for p in list(range(inicio_sw, total_scan + 1)) + list(range(1, inicio_sw)):
            if p not in ocupados_padre:
                nuevo_switch_port = str(p)
                break

    draft = dict(src)
    draft["id"] = None
    draft["name"] = nuevo_nombre
    draft["ip"] = nueva_ip
    draft["mac"] = None
    draft["panel_port"] = nuevo_panel_port
    draft["switch_port"] = nuevo_switch_port
    draft["local_port"] = None
    draft["_is_clone"] = True
    draft["_cloned_from"] = src["name"]
    return draft


def get_site_vlans(site_id):
    rows = query("SELECT device_type, vlan, segment FROM site_vlans WHERE site_id=? ORDER BY vlan, device_type", site_id)
    used_ips = {r["ip"] for r in query("SELECT ip FROM nodes WHERE site_id=? AND ip IS NOT NULL", site_id)}
    result = {}
    for r in rows:
        seg = r["segment"]
        next_ip = sugerir_ip_libre(seg, used_ips) if seg else None
        result[r["device_type"]] = {
            "vlan": r["vlan"],
            "segment": seg,
            "next_ip": next_ip,
        }
    return result


def get_site_ssids(site_id):
    return query("SELECT * FROM site_ssids WHERE site_id=? ORDER BY ssid", site_id)


def save_site_ssid(site_id, f):
    ssid = f.get("ssid", "").strip()
    if not ssid:
        raise ValueError("Escribe el nombre del SSID.")
    band = f.get("band", "Dual 2.4/5GHz").strip() or "Dual 2.4/5GHz"
    vlan = parse_int(f.get("vlan", "").strip(), "VLAN del SSID")
    if vlan is not None and not 1 <= vlan <= 4094:
        raise ValueError("La VLAN del SSID va de 1 a 4094.")
    security = f.get("security", "WPA2/WPA3").strip() or "WPA2/WPA3"
    ap_selected = f.getlist("ap_names")
    ap_scope = ", ".join(ap_selected) if ap_selected else (f.get("ap_scope", "").strip() or "Todos los APs")
    notes = f.get("notes", "").strip() or None
    ssid_id = parse_int(f.get("ssid_id", "").strip(), "ID SSID")
    if ssid_id:
        execute(
            "UPDATE site_ssids SET ssid=?, band=?, vlan=?, security=?, ap_scope=?, notes=? WHERE id=? AND site_id=?",
            ssid, band, vlan, security, ap_scope, notes, ssid_id, site_id
        )
    else:
        execute(
            "INSERT INTO site_ssids(site_id, ssid, band, vlan, security, ap_scope, notes) VALUES(?,?,?,?,?,?,?)",
            site_id, ssid, band, vlan, security, ap_scope, notes
        )


def delete_site_ssid(ssid_id):
    execute("DELETE FROM site_ssids WHERE id=?", ssid_id)


def save_site_subnet(site_id, f):
    name = f.get("name", "").strip()
    cidr_raw = f.get("cidr", "").strip()
    if not name or not cidr_raw or "/" not in cidr_raw:
        raise ValueError("Indica nombre y segmento CIDR válido (ej. 10.10.20.0/24).")
    try:
        net = ipaddress.ip_network(cidr_raw, strict=False)
    except ValueError:
        raise ValueError("Segmento CIDR no válido.")
    vlan = parse_int(f.get("vlan", "").strip(), "VLAN")
    if vlan is not None and not 1 <= vlan <= 4094:
        raise ValueError("La VLAN va de 1 a 4094.")
    gw_raw = f.get("gateway", "").strip()
    if gw_raw:
        try:
            gw_raw = str(ipaddress.ip_address(gw_raw))
        except ValueError:
            raise ValueError("IP de Gateway no válida.")
    else:
        hosts = list(net.hosts())
        gw_raw = str(hosts[0]) if hosts else None
    notes = f.get("notes", "").strip() or None
    execute(
        "INSERT OR REPLACE INTO site_subnets(site_id, name, cidr, vlan, gateway, notes) VALUES(?,?,?,?,?,?)",
        site_id, name, str(net), vlan, gw_raw, notes
    )


def delete_site_subnet(subnet_id):
    execute("DELETE FROM site_subnets WHERE id=?", subnet_id)


def get_site_subnets_report(site_id):
    nodes = query("SELECT id, name, type, ip, vlan FROM nodes WHERE site_id=?", site_id)
    parsed_ips = []
    for n in nodes:
        if n["ip"]:
            try:
                parsed_ips.append((ipaddress.ip_address(n["ip"]), n))
            except ValueError:
                pass

    merged = {}
    for row in query("SELECT * FROM site_subnets WHERE site_id=? ORDER BY cidr", site_id):
        merged[row["cidr"]] = {
            "id": row["id"],
            "source": "custom",
            "name": row["name"],
            "cidr": row["cidr"],
            "vlan": row["vlan"],
            "gateway": row["gateway"],
            "notes": row["notes"] or "",
        }

    for sv in query("SELECT device_type, vlan, segment FROM site_vlans WHERE site_id=? AND segment IS NOT NULL", site_id):
        c = sv["segment"]
        if c not in merged:
            merged[c] = {
                "id": None,
                "source": "policy",
                "name": sv["device_type"],
                "cidr": c,
                "vlan": sv["vlan"],
                "gateway": None,
                "notes": f"Vinculado a VLAN {sv['device_type']}",
            }
        else:
            merged[c]["notes"] = (merged[c]["notes"] + f" | VLAN: {sv['device_type']}").strip(" |")

    report = []
    for cidr, item in merged.items():
        try:
            net = ipaddress.ip_network(cidr, strict=False)
        except ValueError:
            continue
        total_hosts = max(net.num_addresses - 2, 1) if net.version == 4 and net.prefixlen < 31 else net.num_addresses
        hosts_iter = list(net.hosts())
        first_host = str(hosts_iter[0]) if hosts_iter else str(net.network_address)
        last_host = str(hosts_iter[-1]) if hosts_iter else str(net.broadcast_address)
        gw = item["gateway"] or first_host

        matched_nodes = [n for ip_obj, n in parsed_ips if ip_obj in net]
        used_set = {n["ip"] for n in matched_nodes}
        next_free = sugerir_ip_libre(cidr, used_set)
        used_count = len(matched_nodes)
        pct = min(round((used_count / total_hosts) * 100), 100) if total_hosts else 0

        report.append({
            **item,
            "netmask": str(net.netmask),
            "range": f"{first_host} — {last_host}",
            "gateway": gw,
            "total_hosts": total_hosts,
            "used_count": used_count,
            "free_count": max(total_hosts - used_count, 0),
            "pct": pct,
            "next_free": next_free,
            "nodes": matched_nodes,
        })
    return report


def save_site_vlans(site_id, f):
    tipos_list = f.getlist("vlan_type")
    vlans_list = f.getlist("vlan_id")
    segs_list = f.getlist("vlan_seg")

    nuevas = {}
    for t_raw, v_raw, s_raw in zip(tipos_list, vlans_list, segs_list):
        t = t_raw.strip()
        if not t:
            continue
        vlan = parse_int(v_raw.strip(), f"VLAN {t}")
        segment = s_raw.strip()
        if vlan is None and not segment:
            raise ValueError(f"Indica al menos la VLAN ID o el segmento CIDR para '{t}'.")
        if vlan is not None and not 1 <= vlan <= 4094:
            raise ValueError(f"La VLAN de '{t}' debe ir de 1 a 4094.")
        if segment:
            if "/" not in segment:
                raise ValueError(f"El segmento de '{t}' debe llevar prefijo CIDR (ej. 192.168.10.0/24).")
            try:
                segment = str(ipaddress.ip_network(segment, strict=False))
            except ValueError:
                raise ValueError(f"Segmento CIDR no válido para '{t}'.")
        nuevas[t] = (vlan, segment or None)

    with db():
        db().execute("DELETE FROM site_vlans WHERE site_id=?", (site_id,))
        for t, (vlan, segment) in nuevas.items():
            db().execute(
                "INSERT INTO site_vlans(site_id, device_type, vlan, segment) VALUES(?,?,?,?)",
                (site_id, t, vlan, segment)
            )


def add_site(f):
    name = f.get("name", "").strip()
    if not name:
        raise ValueError("Escribe el nombre del site.")
    site_id = execute("INSERT INTO sites(name, location) VALUES(?,?)",
                      name, f.get("location", "").strip())
    save_site_vlans(site_id, f)
    return site_id


def update_site(site_id, f):
    name = f.get("name", "").strip()
    if not name:
        raise ValueError("El nombre del site no puede quedar vacío.")
    execute("UPDATE sites SET name=?, location=? WHERE id=?",
            name, f.get("location", "").strip(), site_id)


def clone_site(src_site_id, f):
    src = get("sites", src_site_id)
    if not src:
        raise ValueError("El site origen no existe.")
    new_name = f.get("name", "").strip() or f"{src['name']} (Copia)"
    new_loc = f.get("location", "").strip() or (src["location"] or "")
    with db():
        cur = db().execute("INSERT INTO sites(name, location) VALUES(?,?)", (new_name, new_loc))
        new_id = cur.lastrowid
        for sv in query("SELECT device_type, vlan, segment FROM site_vlans WHERE site_id=?", src_site_id):
            db().execute(
                "INSERT INTO site_vlans(site_id, device_type, vlan, segment) VALUES(?,?,?,?)",
                (new_id, sv["device_type"], sv["vlan"], sv["segment"])
            )
        for p in query("SELECT name, ports FROM panels WHERE site_id=?", src_site_id):
            db().execute(
                "INSERT INTO panels(site_id, name, ports) VALUES(?,?,?)",
                (new_id, p["name"], p["ports"])
            )
    return new_id


def save_panel(site_id, f, panel_id=None):
    name, ports = f.get("name", "").strip(), f.get("ports", type=int)
    if not name or not ports or not 1 <= ports <= 96:
        raise ValueError("El panel necesita nombre y de 1 a 96 puertos.")
    if not panel_id:
        execute("INSERT INTO panels(site_id, name, ports) VALUES(?,?,?)", site_id, name, ports)
        return
    top = query("SELECT MAX(panel_port) FROM nodes WHERE panel_id=?", panel_id)[0][0]
    if top and ports < top:
        raise ValueError(f"El puerto {top} está ocupado; no puedes dejar menos puertos.")
    execute("UPDATE panels SET name=?, ports=? WHERE id=?", name, ports, panel_id)


def delete_panel(panel_id):
    with db():
        db().execute("UPDATE nodes SET panel_id=NULL, panel_port=NULL WHERE panel_id=?", (panel_id,))
        db().execute("DELETE FROM panels WHERE id=?", (panel_id,))


def etiqueta_puerto_fw(port_num):
    """Etiqueta estándar para puertos de Firewall / FortiGate (1 y 2 como WAN1/WAN2)."""
    if port_num == 1:
        return "wan1"
    if port_num == 2:
        return "wan2"
    return f"port{port_num}"


def etiqueta_puerto_router(port_num, rj45_count):
    """Etiqueta para puertos de Router: 1..rj45 como ETH/RJ45 y los siguientes como SFP (fibra)."""
    rj45 = rj45_count or 0
    if port_num <= rj45:
        return f"ETH{port_num:02d}"
    return f"SFP{port_num - rj45}"


def capacidad_puertos_nodo(node):
    if not node:
        return 0
    t = node["type"]
    if t == "Switch":
        return (node["poe_ports"] or 0) + (node["nopoe_ports"] or 0)
    if t == "Firewall":
        return node["fw_ports"] or 0
    if t == "Router":
        return (node["router_ports"] or 0) + (node["router_sfp_ports"] or 0)
    return 0


def formato_puerto_equipo(node, port_num):
    if not node or not port_num:
        return ""
    t = node["type"]
    if t == "Firewall":
        return etiqueta_puerto_fw(port_num).upper()
    if t == "Router":
        return etiqueta_puerto_router(port_num, node["router_ports"] or 0)
    return f"P{port_num:02d}"


def save_node(site_id, f, node_id=None):
    d = {k: f.get(k, "").strip() or None for k in
         ("name", "type", "device_model", "ip", "mac", "location", "notes", "wan_iface", "switch_port")}

    d["vlan"] = parse_int(f.get("vlan", "").strip(), "VLAN ID")
    d["panel_id"] = parse_int(f.get("panel_id", "").strip(), "Patch panel")
    d["panel_port"] = parse_int(f.get("panel_port", "").strip(), "Puerto del panel")
    d["parent_id"] = parse_int(f.get("parent_id", "").strip(), "Conectado a")
    d["local_port"] = parse_int(f.get("local_port", "").strip(), "Puerto local de este equipo")
    d["poe_ports"] = parse_int(f.get("poe_ports", "").strip(), "Puertos PoE")
    d["nopoe_ports"] = parse_int(f.get("nopoe_ports", "").strip(), "Puertos sin PoE")
    d["fw_ports"] = parse_int(f.get("fw_ports", "").strip(), "Puertos del Firewall")
    d["router_ports"] = parse_int(f.get("router_ports", "").strip(), "Puertos RJ45 del Router")
    d["router_sfp_ports"] = parse_int(f.get("router_sfp_ports", "").strip(), "Puertos Fibra (SFP) del Router")

    if not d["name"] or d["type"] not in TIPOS:
        raise ValueError("El nodo necesita nombre y tipo.")

    if d["vlan"] is None:
        vlan_map = get_site_vlans(site_id)
        if d["type"] in vlan_map and vlan_map[d["type"]]["vlan"]:
            d["vlan"] = vlan_map[d["type"]]["vlan"]

    if d["vlan"] is not None and not 1 <= d["vlan"] <= 4094:
        raise ValueError("La VLAN ID va de 1 a 4094.")

    if d["type"] == "Switch":
        d["fw_ports"] = d["router_ports"] = d["router_sfp_ports"] = None
        for k in ("poe_ports", "nopoe_ports"):
            if not 0 <= (d[k] or 0) <= 96:
                raise ValueError("Los puertos del switch van de 0 a 96.")
        total_nuevo = (d["poe_ports"] or 0) + (d["nopoe_ports"] or 0)
        if total_nuevo < 1:
            raise ValueError("Un Switch debe tener al menos 1 puerto (PoE o sin PoE).")
        if node_id:
            hijos = query("SELECT switch_port FROM nodes WHERE parent_id=?", node_id)
            max_usado = max((num_puerto(h["switch_port"]) or 0 for h in hijos), default=0)
            if total_nuevo < max_usado:
                raise ValueError(f"El puerto {max_usado} de este switch está ocupado; no puedes reducirlo a {total_nuevo}.")
    elif d["type"] == "Firewall":
        d["poe_ports"] = d["nopoe_ports"] = d["router_ports"] = d["router_sfp_ports"] = None
        if d["fw_ports"] is None:
            d["fw_ports"] = 8
        if not 1 <= d["fw_ports"] <= 96:
            raise ValueError("Los puertos del Firewall / FortiGate van de 1 a 96.")
        if node_id:
            hijos = query("SELECT switch_port FROM nodes WHERE parent_id=?", node_id)
            max_usado = max((num_puerto(h["switch_port"]) or 0 for h in hijos), default=0)
            if d["fw_ports"] < max_usado:
                raise ValueError(f"El puerto {max_usado} de este Firewall está ocupado; no puedes reducirlo a {d['fw_ports']}.")
    elif d["type"] == "Router":
        d["poe_ports"] = d["nopoe_ports"] = d["fw_ports"] = None
        for k in ("router_ports", "router_sfp_ports"):
            if not 0 <= (d[k] or 0) <= 96:
                raise ValueError("Los puertos del Router (RJ45 o SFP) van de 0 a 96.")
        total_rt = (d["router_ports"] or 0) + (d["router_sfp_ports"] or 0)
        if total_rt < 1:
            raise ValueError("Un Router debe tener al menos 1 puerto (RJ45 o Fibra SFP).")
        if node_id:
            hijos = query("SELECT switch_port FROM nodes WHERE parent_id=?", node_id)
            max_usado = max((num_puerto(h["switch_port"]) or 0 for h in hijos), default=0)
            if total_rt < max_usado:
                raise ValueError(f"El puerto {max_usado} de este Router está ocupado; no puedes reducirlo a {total_rt}.")
    else:
        d["poe_ports"] = d["nopoe_ports"] = d["fw_ports"] = d["router_ports"] = d["router_sfp_ports"] = None

    if d["type"] == "ISP":
        d["wan_iface"] = (d["wan_iface"] or "wan1").strip()
    else:
        d["wan_iface"] = None

    if d["ip"]:
        try:
            d["ip"] = str(ipaddress.ip_address(d["ip"]))
        except ValueError:
            raise ValueError("Dirección IPv4 o IPv6 no válida.")
        dup = query("SELECT id, name FROM nodes WHERE site_id=? AND ip=?", site_id, d["ip"])
        for row in dup:
            if row["id"] != node_id:
                raise ValueError(f"Conflicto de IP: {d['ip']} ya está asignada a '{row['name']}'.")

    d["mac"] = normalizar_mac(d["mac"])

    if d["type"] in ("ISP", "Switch", "Router", "Firewall"):
        d["panel_id"] = None
        d["panel_port"] = None
    elif d["panel_id"]:
        panel = get("panels", d["panel_id"])
        if not panel or panel["site_id"] != site_id:
            raise ValueError("Ese patch panel no es de este site.")
        if not d["panel_port"] or not 1 <= d["panel_port"] <= panel["ports"]:
            raise ValueError(f"El puerto del panel va de 1 a {panel['ports']}.")
    else:
        d["panel_port"] = None

    current = d["parent_id"]
    padre_directo = get("nodes", current) if current else None
    while current:
        parent = get("nodes", current)
        if not parent or parent["site_id"] != site_id or current == node_id:
            raise ValueError("Enlace no válido: el equipo destino no pertenece al site o formaría un ciclo.")
        current = parent["parent_id"]

    if d["parent_id"] and d["switch_port"]:
        p_num = num_puerto(d["switch_port"])
        cap = capacidad_puertos_nodo(padre_directo)
        if p_num is not None and cap > 0 and not 1 <= p_num <= cap:
            raise ValueError(f"{padre_directo['name']} solo tiene {cap} puertos.")
        if p_num is not None:
            hermanos = query("SELECT id, name, switch_port FROM nodes WHERE parent_id=?", d["parent_id"])
            for h in hermanos:
                if h["id"] != node_id and num_puerto(h["switch_port"]) == p_num:
                    raise ValueError(f"El puerto {p_num} de {padre_directo['name']} ya está ocupado por '{h['name']}'.")
    elif not d["parent_id"]:
        d["switch_port"] = None

    my_cap = capacidad_puertos_nodo(d)
    if my_cap > 0 and d["local_port"] is not None:
        if not 1 <= d["local_port"] <= my_cap:
            raise ValueError(f"El puerto local de '{d['name']}' debe estar entre 1 y {my_cap}.")
        if not d["parent_id"]:
            raise ValueError("Indica en 'Conectado a' a qué equipo se conecta este puerto local.")
        if node_id:
            conflictos_local = query(
                "SELECT id, name FROM nodes WHERE site_id=? AND id!=? AND parent_id=? AND local_port=?",
                site_id, node_id, node_id, d["local_port"]
            )
            if conflictos_local:
                raise ValueError(f"El puerto {d['local_port']} de '{d['name']}' ya está ocupado por '{conflictos_local[0]['name']}'.")
    elif my_cap == 0 or not d["parent_id"]:
        d["local_port"] = None

    if node_id:
        sets = ", ".join(f"{k}=?" for k in d)
        execute(f"UPDATE nodes SET {sets} WHERE id=?", *d.values(), node_id)
    else:
        cols = ", ".join(d)
        marks = ",".join("?" * (len(d) + 1))
        execute(f"INSERT INTO nodes(site_id, {cols}) VALUES({marks})", site_id, *d.values())


def num_puerto(texto):
    digits = re.search(r"(\d+)$", texto or "")
    return int(digits.group(1)) if digits else None


def save_port(kind, owner_id, port, f):
    vlan = parse_int(f.get("vlan", "").strip(), "VLAN ID")
    segment = f.get("segment", "").strip()
    label = (f.get("label") or "").strip() or None
    if label and len(label) > 24:
        raise ValueError("La etiqueta del puerto no debe superar 24 caracteres.")
    if vlan is not None and not 1 <= vlan <= 4094:
        raise ValueError("La VLAN ID va de 1 a 4094.")
    if segment:
        if "/" not in segment:
            raise ValueError("Escribe el segmento con prefijo, ej. 192.168.10.0/24.")
        try:
            segment = str(ipaddress.ip_network(segment, strict=False))
        except ValueError:
            raise ValueError("Segmento de red CIDR no válido (ej. 192.168.10.0/24).")
    execute("INSERT OR REPLACE INTO port_cfg VALUES(?,?,?,?,?,?)",
            kind, owner_id, port, vlan, segment or None, label)