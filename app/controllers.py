"""CONTROLADOR: rutas Flask para sites, rack 19\", topología, Wi-Fi, subredes L3, backup y PIN."""
import csv
import io
import os
import sqlite3
import tempfile
from functools import wraps

from flask import (
    Blueprint, abort, current_app, flash, jsonify, redirect,
    render_template, request, send_file, session, url_for
)

from . import models as m

bp = Blueprint("main", __name__)


def pin_requerido():
    return (current_app.config.get("PIN") or "").strip()


def esta_autenticado():
    if not pin_requerido():
        return True
    return bool(session.get("nettrazo_auth"))


@bp.before_app_request
def exigir_pin():
    if not pin_requerido():
        return
    if request.endpoint in ("main.login", "static") or (request.endpoint and request.endpoint.startswith("static")):
        return
    if not esta_autenticado():
        if request.path.startswith("/api/"):
            return jsonify({"error": "PIN requerido"}), 401
        return redirect(url_for("main.login", next=request.full_path))


def requiere_desbloqueo(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if pin_requerido() and not esta_autenticado():
            flash("Sesión bloqueada. Ingresa el PIN para realizar cambios.")
            return redirect(url_for("main.login", next=request.full_path))
        return fn(*args, **kwargs)
    return wrapper


@bp.route("/login", methods=["GET", "POST"])
def login():
    if not pin_requerido():
        return redirect(url_for("main.index"))
    if request.method == "POST":
        pin_ingresado = (request.form.get("pin") or "").strip()
        if pin_ingresado == pin_requerido():
            session["nettrazo_auth"] = True
            session.permanent = True
            destino = request.form.get("next") or url_for("main.index")
            if not destino.startswith("/"):
                destino = url_for("main.index")
            flash("Consola desbloqueada.")
            return redirect(destino)
        flash("PIN incorrecto.")
    return render_template("login.html", next_url=request.args.get("next", url_for("main.index")))


@bp.route("/logout", methods=["POST"])
def logout():
    session.pop("nettrazo_auth", None)
    flash("Consola bloqueada.")
    return redirect(url_for("main.login"))


def o_404(table, row_id):
    row = m.get(table, row_id)
    if not row:
        abort(404)
    return row


def intentar(fn, *args):
    try:
        return fn(*args)
    except (ValueError, sqlite3.IntegrityError) as e:
        msg = str(e)
        if "UNIQUE constraint failed: sites.name" in msg:
            msg = "Ya existe un site con ese nombre."
        elif "UNIQUE constraint failed: panels.site_id, panels.name" in msg:
            msg = "Ya existe un patch panel con ese nombre en este site."
        elif "UNIQUE constraint failed: nodes.panel_id, nodes.panel_port" in msg:
            msg = "Ese puerto del patch panel ya está ocupado por otro nodo."
        elif "UNIQUE constraint failed: nodes.parent_id, nodes.switch_port" in msg:
            msg = "Ese puerto del equipo padre ya está ocupado por otro nodo."
        elif "UNIQUE constraint failed: site_ssids.site_id, site_ssids.ssid" in msg:
            msg = "Ese SSID ya está registrado en este site."
        elif "UNIQUE constraint failed: site_subnets.site_id, site_subnets.cidr" in msg:
            msg = "Ese segmento CIDR ya está registrado en este site."
        flash(msg)
        return None


def _validar_sqlite_backup(path):
    with open(path, "rb") as f:
        header = f.read(16)
    if header != b"SQLite format 3\x00":
        raise ValueError("El archivo seleccionado no es una base de datos SQLite válida.")
    con = sqlite3.connect(path)
    try:
        tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        requeridas = {"sites", "panels", "nodes", "port_cfg"}
        if not requeridas.issubset(tables):
            faltantes = ", ".join(sorted(requeridas - tables))
            raise ValueError(f"La base de datos no corresponde a NetTrazo (faltan tablas: {faltantes}).")
    finally:
        con.close()


@bp.route("/backup")
def backup_db():
    db_path = current_app.config["DB"]
    if not os.path.exists(db_path):
        flash("No se encontró el archivo de base de datos.")
        return redirect(url_for("main.index"))
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp_path = tmp.name
    tmp.close()
    src = sqlite3.connect(db_path)
    dst = sqlite3.connect(tmp_path)
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()
    return send_file(
        tmp_path,
        as_attachment=True,
        download_name="nettrazo_backup.db",
        mimetype="application/x-sqlite3",
    )


@bp.route("/restore", methods=["POST"])
@requiere_desbloqueo
def restore_db():
    archivo = request.files.get("backup_file")
    if not archivo or not archivo.filename:
        flash("Selecciona un archivo de respaldo (.db) para restaurar.")
        return redirect(url_for("main.index"))
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp_path = tmp.name
    tmp.close()
    try:
        archivo.save(tmp_path)
        _validar_sqlite_backup(tmp_path)
        m.init_db(tmp_path)
        m.close_db()
        db_path = current_app.config["DB"]
        os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        src = sqlite3.connect(tmp_path)
        dst = sqlite3.connect(db_path)
        try:
            src.backup(dst)
        finally:
            dst.close()
            src.close()
        flash("Base de datos restaurada correctamente.")
    except Exception as e:
        flash(f"No se pudo restaurar el respaldo: {e}")
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
    return redirect(url_for("main.index"))


@bp.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        if pin_requerido() and not esta_autenticado():
            flash("Sesión bloqueada. Ingresa el PIN para crear un site.")
            return redirect(url_for("main.login", next=url_for("main.index")))
        sid = intentar(m.add_site, request.form)
        if sid:
            flash("Site creado.")
            return redirect(url_for(".site", site_id=sid))
    sites = m.query("SELECT * FROM sites ORDER BY name")
    total_nodes = m.query("SELECT COUNT(*) FROM nodes")[0][0]
    total_panels = m.query("SELECT COUNT(*) FROM panels")[0][0]
    total_ports = m.query("SELECT COALESCE(SUM(ports), 0) FROM panels")[0][0]
    site_stats = {}
    for s in sites:
        n_cnt = m.query("SELECT COUNT(*) FROM nodes WHERE site_id=?", s["id"])[0][0]
        p_cnt = m.query("SELECT COUNT(*) FROM panels WHERE site_id=?", s["id"])[0][0]
        pts_cnt = m.query("SELECT COALESCE(SUM(ports), 0) FROM panels WHERE site_id=?", s["id"])[0][0]
        site_stats[s["id"]] = {"nodes": n_cnt, "panels": p_cnt, "ports": pts_cnt}
    totales = {
        "sites": len(sites),
        "nodes": total_nodes,
        "panels": total_panels,
        "ports": total_ports,
    }
    return render_template(
        "sites.html", sites=sites, site_stats=site_stats, totales=totales,
        total_nodes=total_nodes, total_panels=total_panels,
        vlan_sugerencias=m.VLAN_SUGERENCIAS,
    )


@bp.route("/site/<int:site_id>/edit", methods=["POST"])
@requiere_desbloqueo
def edit_site(site_id):
    o_404("sites", site_id)
    if intentar(m.update_site, site_id, request.form):
        flash("Datos del site actualizados.")
    return redirect(url_for(".index"))


@bp.route("/site/<int:site_id>/clone", methods=["POST"])
@requiere_desbloqueo
def clone_site_route(site_id):
    o_404("sites", site_id)
    new_id = intentar(m.clone_site, site_id, request.form)
    if new_id:
        flash("Site clonado (VLANs y patch panels replicados).")
        return redirect(url_for(".site", site_id=new_id))
    return redirect(url_for(".index"))


@bp.route("/site/<int:site_id>/delete", methods=["POST"])
@requiere_desbloqueo
def delete_site(site_id):
    o_404("sites", site_id)
    m.execute("DELETE FROM sites WHERE id=?", site_id)
    flash("Site eliminado.")
    return redirect(url_for(".index"))


@bp.route("/site/<int:site_id>/vlans", methods=["POST"])
@requiere_desbloqueo
def update_site_vlans(site_id):
    o_404("sites", site_id)
    if intentar(m.save_site_vlans, site_id, request.form):
        flash("Reglas de VLAN por tipo de equipo actualizadas.")
    return redirect(url_for(".site", site_id=site_id))


@bp.route("/site/<int:site_id>/ssids", methods=["POST"])
@requiere_desbloqueo
def save_ssid(site_id):
    o_404("sites", site_id)
    if intentar(m.save_site_ssid, site_id, request.form):
        flash("Red Wi-Fi (SSID) guardada.")
    return redirect(url_for(".site", site_id=site_id))


@bp.route("/ssid/<int:ssid_id>/delete", methods=["POST"])
@requiere_desbloqueo
def delete_ssid(ssid_id):
    row = o_404("site_ssids", ssid_id)
    m.delete_site_ssid(ssid_id)
    flash("SSID eliminado.")
    return redirect(url_for(".site", site_id=row["site_id"]))


@bp.route("/site/<int:site_id>/subnets", methods=["POST"])
@requiere_desbloqueo
def save_subnet(site_id):
    o_404("sites", site_id)
    if intentar(m.save_site_subnet, site_id, request.form):
        flash("Segmento de red guardado.")
    return redirect(url_for(".site", site_id=site_id))


@bp.route("/subnet/<int:subnet_id>/delete", methods=["POST"])
@requiere_desbloqueo
def delete_subnet(subnet_id):
    row = o_404("site_subnets", subnet_id)
    m.delete_site_subnet(subnet_id)
    flash("Segmento eliminado.")
    return redirect(url_for(".site", site_id=row["site_id"]))


def _kind_de_nodo(node):
    if not node:
        return ""
    t = node["type"]
    if t == "Switch":
        return "switch"
    if t == "Firewall":
        return "firewall"
    if t == "Router":
        return "router"
    return ""


def _etiqueta_puerto_con_alias(kind, owner_id, port_num, fallback_label, cfg_map):
    c = cfg_map.get((kind, owner_id, port_num)) if kind and owner_id and port_num else None
    if c and c["label"]:
        return c["label"]
    return fallback_label


def _construir_trazado_fisico(node, node_by_id, panel_by_id, cfg_map):
    """Construye la ruta física completa extremo a extremo de un nodo y los puertos del rack que toca."""
    pasos = []
    rack_ports = []  # lista de "kind-ownerId-port"

    if node["panel_id"] and node["panel_id"] in panel_by_id and node["panel_port"]:
        panel = panel_by_id[node["panel_id"]]
        p_alias = _etiqueta_puerto_con_alias("panel", panel["id"], node["panel_port"], f"P{node['panel_port']:02d}", cfg_map)
        pasos.append(f"{panel['name']}:{p_alias}")
        rack_ports.append(f"panel-{panel['id']}-{node['panel_port']}")

    visitados = {node["id"]}
    actual = node
    while actual["parent_id"] and actual["parent_id"] in node_by_id and actual["parent_id"] not in visitados:
        visitados.add(actual["parent_id"])
        padre = node_by_id[actual["parent_id"]]
        p_kind = _kind_de_nodo(padre)
        p_num = m.num_puerto(actual["switch_port"])

        # Si el nodo actual también tiene puerto local en el rack, marcarlo
        a_kind = _kind_de_nodo(actual)
        if a_kind and actual["local_port"]:
            rack_ports.append(f"{a_kind}-{actual['id']}-{actual['local_port']}")

        if p_num:
            base_lbl = m.formato_puerto_equipo(padre, p_num)
            p_lbl = _etiqueta_puerto_con_alias(p_kind, padre["id"], p_num, base_lbl, cfg_map)
            pasos.append(f"{padre['name']}:{p_lbl}")
            if p_kind:
                rack_ports.append(f"{p_kind}-{padre['id']}-{p_num}")
        else:
            pasos.append(padre["name"])

        actual = padre

    # Si el último salto (ej. Router/Firewall) tiene puerto local hacia su padre, incluirlo
    last_kind = _kind_de_nodo(actual)
    if last_kind and actual["local_port"]:
        rack_ports.append(f"{last_kind}-{actual['id']}-{actual['local_port']}")

    return {
        "steps": pasos,
        "summary": " → ".join([node["name"]] + pasos) if pasos else "",
        "rack_ports": list(dict.fromkeys(rack_ports)),
    }


@bp.route("/site/<int:site_id>")
def site(site_id):
    s = o_404("sites", site_id)
    panels = m.query("SELECT * FROM panels WHERE site_id=? ORDER BY name", site_id)
    raw_nodes = m.query("SELECT * FROM nodes WHERE site_id=? ORDER BY name", site_id)
    panel_by_id = {p["id"]: p for p in panels}
    node_by_id = {n["id"]: n for n in raw_nodes}
    cfg = {(r["kind"], r["owner_id"], r["port"]): r for r in m.query("SELECT * FROM port_cfg")}

    nodes = []
    for n in raw_nodes:
        d = dict(n)
        d["panel_name"] = panel_by_id[n["panel_id"]]["name"] if n["panel_id"] in panel_by_id else None
        parent = node_by_id[n["parent_id"]] if n["parent_id"] in node_by_id else None
        d["parent_name"] = parent["name"] if parent else None
        p_num = m.num_puerto(n["switch_port"])
        base_parent_lbl = m.formato_puerto_equipo(parent, p_num) if parent and p_num else (n["switch_port"] or "")
        d["parent_port_label"] = _etiqueta_puerto_con_alias(
            _kind_de_nodo(parent), parent["id"] if parent else None, p_num, base_parent_lbl, cfg
        ) if parent and p_num else base_parent_lbl

        base_local_lbl = m.formato_puerto_equipo(n, n["local_port"]) if n["local_port"] else ""
        d["local_port_label"] = _etiqueta_puerto_con_alias(
            _kind_de_nodo(n), n["id"], n["local_port"], base_local_lbl, cfg
        ) if n["local_port"] else ""

        trace = _construir_trazado_fisico(n, node_by_id, panel_by_id, cfg)
        d["trace_steps"] = trace["steps"]
        d["trace_summary"] = trace["summary"]
        d["trace_ports"] = trace["rack_ports"]
        nodes.append(d)

    used = {(n["panel_id"], n["panel_port"]): n for n in nodes if n["panel_id"] and n["panel_port"]}

    links = {}
    for n in nodes:
        if n["parent_id"] and n["parent_id"] in node_by_id:
            p_num = m.num_puerto(n["switch_port"])
            if p_num:
                links[(n["parent_id"], p_num)] = {
                    "node": n,
                    "role": "child",
                    "peer_port_label": n["local_port_label"],
                }
        if n["local_port"] and n["parent_id"] and n["parent_id"] in node_by_id:
            parent = node_by_id[n["parent_id"]]
            p_num = m.num_puerto(n["switch_port"])
            links[(n["id"], n["local_port"])] = {
                "node": parent,
                "role": "parent",
                "peer_port_label": n["parent_port_label"],
            }

    site_vlans = m.get_site_vlans(site_id)
    ssids = m.get_site_ssids(site_id)
    subnets = m.get_site_subnets_report(site_id)

    # Construir lista consolidada de VLANs activas en el site para el filtro visual del rack
    vlan_catalog = {}
    for label, sv in site_vlans.items():
        if sv.get("vlan"):
            vlan_catalog[sv["vlan"]] = label
    for sub in subnets:
        if sub.get("vlan") and sub["vlan"] not in vlan_catalog:
            vlan_catalog[sub["vlan"]] = sub["name"]
    for n in nodes:
        if n["vlan"] and n["vlan"] not in vlan_catalog:
            vlan_catalog[n["vlan"]] = n["type"]
    for (k, oid, pnum), c_row in cfg.items():
        if c_row["vlan"] and c_row["vlan"] not in vlan_catalog:
            if (k == "panel" and oid in panel_by_id) or (k != "panel" and oid in node_by_id):
                vlan_catalog[c_row["vlan"]] = c_row["label"] or f"VLAN {c_row['vlan']}"

    rack_vlans = [{"id": vid, "label": vlan_catalog[vid]} for vid in sorted(vlan_catalog)]

    # Modo edición o clonación de nodo
    edit = None
    is_clone = False
    if "edit" in request.args:
        row = m.get("nodes", request.args["edit"])
        if row and row["site_id"] == site_id:
            edit = dict(row)
    elif "clone" in request.args:
        clone_id = request.args.get("clone", type=int)
        if clone_id:
            edit = m.construir_draft_clon_nodo(site_id, clone_id)
            is_clone = bool(edit)

    return render_template(
        "site.html", site=s, panels=panels, nodes=nodes, used=used,
        links=links, cfg=cfg, edit=edit, is_clone=is_clone,
        tipos=m.TIPOS, colores=m.COLORES, iconos=m.ICONOS_SVG,
        site_vlans=site_vlans, vlan_sugerencias=m.VLAN_SUGERENCIAS,
        ssids=ssids, subnets=subnets, rack_vlans=rack_vlans,
    )


@bp.route("/site/<int:site_id>/export.csv")
def export_csv(site_id):
    s = o_404("sites", site_id)
    panels = {p["id"]: p["name"] for p in m.query("SELECT * FROM panels WHERE site_id=?", site_id)}
    raw_nodes = m.query("SELECT * FROM nodes WHERE site_id=? ORDER BY name", site_id)
    node_names = {n["id"]: n["name"] for n in raw_nodes}

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "ID", "Nombre", "Tipo", "Modelo", "Interfaz WAN", "IP", "MAC", "VLAN",
        "Patch Panel", "Puerto Panel", "Conectado a", "Puerto Equipo Destino", "Puerto Local Equipo",
        "Puertos PoE", "Puertos sin PoE", "Puertos Firewall",
        "Puertos Router RJ45", "Puertos Router Fibra SFP",
        "Ubicación", "Notas"
    ])
    for n in raw_nodes:
        writer.writerow([
            n["id"], n["name"], n["type"], n["device_model"] or "", n["wan_iface"] or "",
            n["ip"] or "", n["mac"] or "", n["vlan"] or "",
            panels.get(n["panel_id"], ""), n["panel_port"] or "",
            node_names.get(n["parent_id"], ""), n["switch_port"] or "", n["local_port"] or "",
            n["poe_ports"] or "", n["nopoe_ports"] or "", n["fw_ports"] or "",
            n["router_ports"] or "", n["router_sfp_ports"] or "",
            n["location"] or "", n["notes"] or ""
        ])

    mem = io.BytesIO(buf.getvalue().encode("utf-8-sig"))
    mem.seek(0)
    safe_name = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in s["name"])
    return send_file(mem, mimetype="text/csv", as_attachment=True, download_name=f"{safe_name}_inventario.csv")


@bp.route("/site/<int:site_id>/panel", methods=["POST"])
@requiere_desbloqueo
def add_panel(site_id):
    o_404("sites", site_id)
    if intentar(m.save_panel, site_id, request.form):
        flash("Patch panel agregado.")
    return redirect(url_for(".site", site_id=site_id))


@bp.route("/panel/<int:panel_id>/edit", methods=["POST"])
@requiere_desbloqueo
def edit_panel(panel_id):
    p = o_404("panels", panel_id)
    if intentar(m.save_panel, p["site_id"], request.form, panel_id):
        flash("Patch panel actualizado.")
    return redirect(url_for(".site", site_id=p["site_id"]))


@bp.route("/panel/<int:panel_id>/delete", methods=["POST"])
@requiere_desbloqueo
def delete_panel(panel_id):
    p = o_404("panels", panel_id)
    m.delete_panel(panel_id)
    flash("Patch panel eliminado.")
    return redirect(url_for(".site", site_id=p["site_id"]))


@bp.route("/site/<int:site_id>/node", methods=["POST"])
@requiere_desbloqueo
def save_node(site_id):
    o_404("sites", site_id)
    nid = request.form.get("id", type=int)
    if intentar(m.save_node, site_id, request.form, nid):
        flash("Nodo actualizado." if nid else "Nodo agregado.")
    return redirect(url_for(".site", site_id=site_id))


@bp.route("/node/<int:node_id>/delete", methods=["POST"])
@requiere_desbloqueo
def delete_node(node_id):
    n = o_404("nodes", node_id)
    m.execute("DELETE FROM nodes WHERE id=?", node_id)
    flash("Nodo eliminado.")
    return redirect(url_for(".site", site_id=n["site_id"]))


@bp.route("/port/<any(panel,switch,firewall,router):kind>/<int:owner_id>/<int:port>", methods=["GET", "POST"])
def port(kind, owner_id, port):
    owner = o_404("panels" if kind == "panel" else "nodes", owner_id)
    if kind == "panel":
        max_ports = owner["ports"]
    elif kind == "switch":
        max_ports = (owner["poe_ports"] or 0) + (owner["nopoe_ports"] or 0)
    elif kind == "firewall":
        max_ports = owner["fw_ports"] or 0
    else:
        max_ports = (owner["router_ports"] or 0) + (owner["router_sfp_ports"] or 0)

    if not 1 <= port <= max_ports:
        abort(404)

    site_id = owner["site_id"]

    if request.method == "POST":
        if pin_requerido() and not esta_autenticado():
            flash("Sesión bloqueada. Ingresa el PIN para guardar cambios en el puerto.")
            return redirect(url_for("main.login", next=request.path))
        action = request.form.get("action", "port_cfg")
        if action == "save_port_node":
            node_id = request.form.get("node_id", type=int)
            form_data = request.form.to_dict()
            if kind == "panel":
                form_data["panel_id"] = str(owner_id)
                form_data["panel_port"] = str(port)
            else:
                form_data["parent_id"] = str(owner_id)
                form_data["switch_port"] = str(port)
            if intentar(m.save_node, site_id, form_data, node_id):
                flash(f"Nodo guardado y conectado en {owner['name']} puerto {port}.")
                return redirect(url_for(".site", site_id=site_id))
            return redirect(request.path)
        elif action == "link_existing_node":
            target_id = request.form.get("existing_node_id", type=int)
            if not target_id:
                flash("Selecciona un dispositivo existente para relacionar.")
                return redirect(request.path)
            target_node = o_404("nodes", target_id)
            if target_node["site_id"] != site_id or target_id == owner_id:
                flash("Ese dispositivo no es válido para este enlace.")
                return redirect(request.path)
            form_data = {k: ("" if target_node[k] is None else str(target_node[k])) for k in target_node.keys()}
            if kind == "panel":
                form_data["panel_id"] = str(owner_id)
                form_data["panel_port"] = str(port)
            else:
                form_data["parent_id"] = str(owner_id)
                form_data["switch_port"] = str(port)
                form_data["local_port"] = (request.form.get("existing_local_port") or "").strip()
            if intentar(m.save_node, site_id, form_data, target_id):
                flash(f"'{target_node['name']}' relacionado con {owner['name']} puerto {port}.")
                return redirect(url_for(".site", site_id=site_id))
            return redirect(request.path)
        elif action == "unlink_node":
            target_id = request.form.get("unlink_node_id", type=int)
            if target_id:
                target_node = o_404("nodes", target_id)
                form_data = {k: ("" if target_node[k] is None else str(target_node[k])) for k in target_node.keys()}
                if kind == "panel":
                    form_data["panel_id"] = ""
                    form_data["panel_port"] = ""
                elif target_node["parent_id"] == owner_id and m.num_puerto(target_node["switch_port"]) == port:
                    form_data["parent_id"] = ""
                    form_data["switch_port"] = ""
                    form_data["local_port"] = ""
                elif target_node["id"] == owner_id and target_node["local_port"] == port:
                    form_data["parent_id"] = ""
                    form_data["switch_port"] = ""
                    form_data["local_port"] = ""
                if intentar(m.save_node, site_id, form_data, target_id):
                    flash(f"Enlace de '{target_node['name']}' liberado.")
                    return redirect(url_for(".site", site_id=site_id))
            return redirect(request.path)
        else:
            if intentar(m.save_port, kind, owner_id, port, request.form):
                flash(f"Configuración del puerto {port} en {owner['name']} guardada.")
                return redirect(url_for(".site", site_id=site_id))
            return redirect(request.path)

    if kind == "panel":
        found = m.query("SELECT * FROM nodes WHERE panel_id=? AND panel_port=?", owner_id, port)
        avail_tipos = [t for t in m.TIPOS if t not in ("ISP", "Router", "Firewall", "Switch")]
    else:
        children = [n for n in m.query("SELECT * FROM nodes WHERE parent_id=?", owner_id)
                    if m.num_puerto(n["switch_port"]) == port]
        parents = []
        if owner["parent_id"] and owner["local_port"] == port:
            p_row = m.get("nodes", owner["parent_id"])
            if p_row:
                parents.append(p_row)
        found = children + parents
        if kind == "switch":
            avail_tipos = [t for t in m.TIPOS if t != "ISP"]
        elif kind == "firewall":
            avail_tipos = [t for t in m.TIPOS if t != "Firewall"]
        else:
            avail_tipos = [t for t in m.TIPOS if t != "Router"]

    rows = m.query("SELECT * FROM port_cfg WHERE kind=? AND owner_id=? AND port=?", kind, owner_id, port)
    cfg_row = rows[0] if rows else None
    all_nodes = m.query("SELECT * FROM nodes WHERE site_id=? ORDER BY name", site_id)
    all_panels = m.query("SELECT * FROM panels WHERE site_id=? ORDER BY name", site_id)

    links = {}
    for n in all_nodes:
        if n["parent_id"]:
            p_num = m.num_puerto(n["switch_port"])
            if p_num:
                links[(n["parent_id"], p_num)] = n
        if n["local_port"]:
            links[(n["id"], n["local_port"])] = n

    site_vlans = m.get_site_vlans(site_id)

    if cfg_row and cfg_row["label"]:
        port_label = cfg_row["label"]
    elif kind == "firewall":
        port_label = m.etiqueta_puerto_fw(port)
    elif kind == "router":
        port_label = m.etiqueta_puerto_router(port, owner["router_ports"] or 0)
    else:
        port_label = f"P{'%02d' % port}"

    return render_template(
        "port.html", kind=kind, owner=owner, port=port, found=found,
        cfg=cfg_row,
        nodes=all_nodes, panels=all_panels, links=links,
        tipos=avail_tipos, site_vlans=site_vlans,
        fw_label=port_label
    )


@bp.route("/api/site/<int:site_id>/topology")
def api_topology(site_id):
    o_404("sites", site_id)
    nodes = m.query("SELECT * FROM nodes WHERE site_id=?", site_id)
    panels = m.query("SELECT * FROM panels WHERE site_id=?", site_id)
    return jsonify({
        "site_id": site_id,
        "nodes": [dict(n) for n in nodes],
        "panels": [dict(p) for p in panels],
    })