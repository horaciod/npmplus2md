#!/usr/bin/env python3
"""Exporta sitios, URLs y configuraciones especiales de una base SQLite de NPMplus a Markdown.

Por seguridad, este script NO consulta ni exporta columnas con credenciales o secretos
(por ejemplo: `access_list_auth.password`, `auth.secret`, `certificate.meta`, `setting`).
"""

import argparse
import json
import sqlite3
from datetime import datetime
from pathlib import Path


def parse_json(raw: str | None, default):
    if not raw:
        return default
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return default


def format_date(val: str | None) -> str:
    if not val:
        return "-"
    return val.split(" ")[0]


def load_certificates(cur: sqlite3.Cursor) -> dict[int, dict]:
    rows = cur.execute(
        "SELECT id, provider, nice_name, domain_names, expires_on, is_deleted FROM certificate"
    ).fetchall()
    return {r["id"]: dict(r) for r in rows}


def load_access_lists(cur: sqlite3.Cursor) -> tuple[dict[int, dict], dict[int, list[int]]]:
    al_rows = cur.execute(
        "SELECT id, name, satisfy_any, pass_auth, is_deleted FROM access_list WHERE is_deleted = 0"
    ).fetchall()
    auth_rows = cur.execute(
        "SELECT access_list_id, username FROM access_list_auth ORDER BY id"
    ).fetchall()
    users_by_al: dict[int, list[str]] = {}
    for a in auth_rows:
        users_by_al.setdefault(a["access_list_id"], []).append(a["username"])

    access_lists = {}
    for r in al_rows:
        d = dict(r)
        d["usernames"] = users_by_al.get(r["id"], [])
        access_lists[r["id"]] = d

    ph_al_rows = cur.execute(
        "SELECT proxy_host_id, access_list_id FROM npmplus_proxy_host_access_list"
    ).fetchall()
    ph_to_al: dict[int, list[int]] = {}
    for r in ph_al_rows:
        ph_to_al.setdefault(r["proxy_host_id"], []).append(r["access_list_id"])

    return access_lists, ph_to_al


def get_host_access_list_ids(row: sqlite3.Row, ph_to_al: dict[int, list[int]]) -> list[int]:
    ids: list[int] = []
    if row["access_list_id"]:
        ids.append(row["access_list_id"])
    for aid in parse_json(row["npmplus_access_list_ids"], []):
        if isinstance(aid, int) and aid not in ids:
            ids.append(aid)
    for aid in ph_to_al.get(row["id"], []):
        if aid not in ids:
            ids.append(aid)
    return ids


def collect_proxy_flags(row: sqlite3.Row) -> list[str]:
    flags: list[str] = []
    if row["ssl_forced"]:
        flags.append("Force SSL")
    if row["http2_support"]:
        flags.append("HTTP/2")
    if row["npmplus_http3_support"]:
        flags.append("HTTP/3")
    if row["hsts_enabled"]:
        flags.append("HSTS" + ("+Sub" if row["hsts_subdomains"] else ""))
    if row["allow_websocket_upgrade"]:
        flags.append("WebSocket")
    if row["caching_enabled"]:
        flags.append("Cache")
    if row["block_exploits"]:
        flags.append("Block Exploits")
    if row["trust_forwarded_proto"]:
        flags.append("Trust X-Forwarded-Proto")
    if row["npmplus_crowdsec_appsec"]:
        flags.append("CrowdSec AppSec")
    if row["npmplus_auth_request"] and row["npmplus_auth_request"] != "none":
        flags.append(f"Auth Request: `{row['npmplus_auth_request']}`")
    if row["npmplus_auth_request_upstream"]:
        flags.append(f"Auth Upstream: `{row['npmplus_auth_request_upstream']}`")
    if row["npmplus_disable_uri_sanitisation"]:
        flags.append("Disable URI Sanitisation")
    if row["npmplus_spoof_host_header"]:
        flags.append("Spoof Host Header")
    if row["npmplus_upstream_compression"]:
        flags.append("Upstream Compression")
    if row["npmplus_fancyindex"]:
        flags.append("FancyIndex")
    if row["npmplus_noindex"]:
        flags.append("NoIndex")
    if row["npmplus_proxy_request_buffering"]:
        flags.append("Req Buffering")
    if row["npmplus_proxy_response_buffering"]:
        flags.append("Resp Buffering")
    if row["npmplus_x_frame_options"] and row["npmplus_x_frame_options"] != "SAMEORIGIN":
        flags.append(f"X-Frame-Options: `{row['npmplus_x_frame_options']}`")
    return flags


def collect_special_summary(
    row: sqlite3.Row,
    locations: list[dict],
    al_ids: list[int],
    access_lists: dict[int, dict],
) -> list[str]:
    notes: list[str] = []
    if row["npmplus_auth_request"] and row["npmplus_auth_request"] != "none":
        notes.append(f"auth:{row['npmplus_auth_request']}")
    if row["npmplus_crowdsec_appsec"]:
        notes.append("CrowdSec")
    if al_ids:
        names = [access_lists[i]["name"] for i in al_ids if i in access_lists]
        notes.append(f"ACL({', '.join(names) or len(al_ids)})")
    if locations:
        notes.append(f"Locations({len(locations)})")
    if row["advanced_config"] and row["advanced_config"].strip():
        notes.append("advanced_config")
    if row["npmplus_location_config"] and row["npmplus_location_config"].strip():
        notes.append("npmplus_location_config")
    if row["npmplus_disable_uri_sanitisation"]:
        notes.append("no-uri-sanitise")
    if row["trust_forwarded_proto"]:
        notes.append("trust-proto")
    if row["allow_websocket_upgrade"]:
        notes.append("WS")
    if row["npmplus_http3_support"]:
        notes.append("HTTP/3")
    if row["hsts_enabled"]:
        notes.append("HSTS")
    if row["caching_enabled"]:
        notes.append("Cache")
    if row["block_exploits"]:
        notes.append("BlockExploits")
    return notes


def is_special_host(row: sqlite3.Row, locations: list[dict], al_ids: list[int]) -> bool:
    return bool(
        locations
        or (row["advanced_config"] and row["advanced_config"].strip())
        or (row["npmplus_location_config"] and row["npmplus_location_config"].strip())
        or al_ids
        or (row["npmplus_auth_request"] and row["npmplus_auth_request"] != "none")
        or row["npmplus_crowdsec_appsec"]
        or row["npmplus_disable_uri_sanitisation"]
        or row["npmplus_spoof_host_header"]
        or row["npmplus_upstream_compression"]
        or row["npmplus_fancyindex"]
        or row["npmplus_noindex"]
        or row["hsts_enabled"]
        or row["caching_enabled"]
        or row["block_exploits"]
        or row["npmplus_http3_support"]
        or (row["npmplus_x_frame_options"] and row["npmplus_x_frame_options"] != "SAMEORIGIN")
    )


def format_cert(cert_id: int | None, certs: dict[int, dict]) -> str:
    if not cert_id:
        return "Sin SSL"
    c = certs.get(cert_id)
    if not c:
        return f"Cert #{cert_id} (no encontrado)"
    name = c["nice_name"] or ", ".join(parse_json(c["domain_names"], []))
    exp = format_date(c["expires_on"])
    return f"{name} (vence {exp})"


def render_markdown(db_path: Path) -> str:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    certs = load_certificates(cur)
    access_lists, ph_to_al = load_access_lists(cur)

    proxy_hosts = cur.execute(
        """
        SELECT
            id, domain_names, forward_scheme, forward_host, forward_port,
            access_list_id, certificate_id, ssl_forced, caching_enabled,
            block_exploits, advanced_config, allow_websocket_upgrade,
            http2_support, enabled, locations, hsts_enabled, hsts_subdomains,
            trust_forwarded_proto, npmplus_proxy_request_buffering,
            npmplus_proxy_response_buffering, npmplus_noindex,
            npmplus_x_frame_options, npmplus_auth_request,
            npmplus_http3_support, npmplus_crowdsec_appsec,
            npmplus_upstream_compression, npmplus_fancyindex,
            npmplus_location_config, npmplus_access_list_ids,
            npmplus_access_list_type, npmplus_auth_request_upstream,
            npmplus_disable_uri_sanitisation, npmplus_spoof_host_header
        FROM proxy_host
        WHERE is_deleted = 0
        ORDER BY id
        """
    ).fetchall()
    redirections = cur.execute(
        """
        SELECT
            id, domain_names, forward_domain_name, preserve_path,
            certificate_id, ssl_forced, block_exploits, advanced_config,
            http2_support, enabled, hsts_enabled, hsts_subdomains,
            forward_scheme, forward_http_code, npmplus_http3_support
        FROM redirection_host
        WHERE is_deleted = 0
        ORDER BY id
        """
    ).fetchall()
    dead_hosts = cur.execute(
        "SELECT id FROM dead_host WHERE is_deleted = 0 ORDER BY id"
    ).fetchall()
    streams = cur.execute(
        "SELECT id FROM stream WHERE is_deleted = 0 ORDER BY id"
    ).fetchall()

    enabled_ph = sum(1 for r in proxy_hosts if r["enabled"])
    disabled_ph = len(proxy_hosts) - enabled_ph

    lines: list[str] = []
    lines.append("# Inventario de Sitios y Configuraciones NPMplus")
    lines.append("")
    lines.append(f"- **Base de datos**: `{db_path.name}`")
    lines.append(f"- **Generado**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(
        f"- **Proxy Hosts (no eliminados)**: {len(proxy_hosts)} "
        f"({enabled_ph} activos, {disabled_ph} deshabilitados)"
    )
    lines.append(f"- **Redirection Hosts**: {len(redirections)}")
    lines.append(f"- **Dead Hosts (404)**: {len(dead_hosts)}")
    lines.append(f"- **Streams**: {len(streams)}")
    lines.append("")

    # Tabla resumen de Proxy Hosts
    lines.append("## Tabla Resumen de Proxy Hosts")
    lines.append("")
    lines.append("| ID | URLs / Dominios | Destino | Estado | SSL | Config. Especiales |")
    lines.append("|---:|---|---|---|---|---|")

    special_hosts: list[tuple[sqlite3.Row, list[dict], list[int]]] = []

    for r in proxy_hosts:
        domains = parse_json(r["domain_names"], [])
        scheme = "https" if r["certificate_id"] else "http"
        urls_str = "<br>".join(f"`{scheme}://{d}`" for d in domains) or "-"
        dest = f"`{r['forward_scheme']}://{r['forward_host']}:{r['forward_port']}`"
        status = "Activo" if r["enabled"] else "Deshabilitado"
        ssl_info = format_cert(r["certificate_id"], certs)
        if r["ssl_forced"]:
            ssl_info += " [Force]"

        locations = parse_json(r["locations"], [])
        al_ids = get_host_access_list_ids(r, ph_to_al)
        notes = collect_special_summary(r, locations, al_ids, access_lists)
        notes_str = ", ".join(notes) if notes else "-"

        lines.append(
            f"| {r['id']} | {urls_str} | {dest} | {status} | {ssl_info} | {notes_str} |"
        )

        if is_special_host(r, locations, al_ids):
            special_hosts.append((r, locations, al_ids))

    lines.append("")

    # Redirection Hosts
    if redirections:
        lines.append("## Redirection Hosts")
        lines.append("")
        lines.append("| ID | Dominio Origen | Destino | Código | Preserve Path | Estado | SSL |")
        lines.append("|---:|---|---|---:|:---:|---|---|")
        for r in redirections:
            domains = parse_json(r["domain_names"], [])
            src = ", ".join(f"`{d}`" for d in domains)
            dst = f"`{r['forward_scheme']}://{r['forward_domain_name']}`"
            status = "Activo" if r["enabled"] else "Deshabilitado"
            preserve = "Sí" if r["preserve_path"] else "No"
            ssl_info = format_cert(r["certificate_id"], certs)
            if r["ssl_forced"]:
                ssl_info += " [Force]"
            lines.append(
                f"| {r['id']} | {src} | {dst} | {r['forward_http_code']} | {preserve} | {status} | {ssl_info} |"
            )
        lines.append("")

    # Detalle de sitios con configuraciones especiales
    lines.append("## Detalle de Sitios con Configuraciones Especiales")
    lines.append("")
    if not special_hosts:
        lines.append("_No se encontraron sitios con configuraciones especiales._")
    else:
        for r, locations, al_ids in special_hosts:
            domains = parse_json(r["domain_names"], [])
            title = ", ".join(domains) or f"Proxy Host #{r['id']}"
            status = "Activo" if r["enabled"] else "Deshabilitado"
            lines.append(f"### [{r['id']}] {title} ({status})")
            lines.append("")
            lines.append(
                f"- **Destino principal**: `{r['forward_scheme']}://{r['forward_host']}:{r['forward_port']}`"
            )
            lines.append(f"- **Certificado SSL**: {format_cert(r['certificate_id'], certs)}")
            if r["certificate_id"] and r["certificate_id"] in certs:
                c = certs[r["certificate_id"]]
                lines.append(f"  - Proveedor: `{c['provider']}` | Vence: `{c['expires_on']}`")

            flags = collect_proxy_flags(r)
            if flags:
                lines.append(f"- **Flags activos**: {', '.join(flags)}")

            if al_ids:
                al_parts = []
                for aid in al_ids:
                    al = access_lists.get(aid)
                    if al:
                        users = ", ".join(f"`{u}`" for u in al["usernames"]) or "sin usuarios"
                        al_parts.append(
                            f"**{al['name']}** (ID {aid}, usuarios: {users}, satisfy_any={al['satisfy_any']}, pass_auth={al['pass_auth']})"
                        )
                    else:
                        al_parts.append(f"ID {aid}")
                lines.append(f"- **Access Lists**: {'; '.join(al_parts)}")

            if locations:
                lines.append(f"- **Locations personalizadas ({len(locations)})**:")
                for idx, loc in enumerate(locations, 1):
                    l_enabled = "habilitada" if loc.get("npmplus_enabled", True) else "deshabilitada (`npmplus_enabled: false`)"
                    l_path = loc.get("path", "/")
                    l_dest = f"{loc.get('forward_scheme', '')}://{loc.get('forward_host', '')}:{loc.get('forward_port', '')}"
                    l_flags = []
                    if loc.get("allow_websocket_upgrade"):
                        l_flags.append("WebSocket")
                    if loc.get("npmplus_crowdsec_appsec"):
                        l_flags.append("CrowdSec")
                    if loc.get("npmplus_auth_request") and loc.get("npmplus_auth_request") != "none":
                        l_flags.append(f"Auth: `{loc['npmplus_auth_request']}`")
                    if loc.get("caching_enabled"):
                        l_flags.append("Cache")
                    if loc.get("block_exploits"):
                        l_flags.append("Block Exploits")
                    if loc.get("npmplus_disable_uri_sanitisation"):
                        l_flags.append("Disable URI Sanitisation")
                    flags_txt = f" | Flags: {', '.join(l_flags)}" if l_flags else ""
                    lines.append(f"  {idx}. `{l_path}` -> `{l_dest}` ({l_enabled}){flags_txt}")
                    if loc.get("advanced_config") and loc["advanced_config"].strip():
                        lines.append("")
                        lines.append("     ```nginx")
                        for adv_line in loc["advanced_config"].strip().splitlines():
                            lines.append(f"     {adv_line}")
                        lines.append("     ```")

            if r["npmplus_location_config"] and r["npmplus_location_config"].strip():
                lines.append("- **npmplus_location_config**:")
                lines.append("  ```nginx")
                for cfg_line in r["npmplus_location_config"].strip().splitlines():
                    lines.append(f"  {cfg_line}")
                lines.append("  ```")

            if r["advanced_config"] and r["advanced_config"].strip():
                lines.append("- **advanced_config**:")
                lines.append("  ```nginx")
                for adv_line in r["advanced_config"].strip().splitlines():
                    lines.append(f"  {adv_line}")
                lines.append("  ```")

            lines.append("")

    conn.close()
    return "\n".join(lines).rstrip() + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Exporta sitios y configuraciones de NPMplus SQLite a Markdown."
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=Path("db_backup.sqlite"),
        help="Ruta a la base de datos SQLite de NPMplus (por defecto: db_backup.sqlite)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("npmplus_sites.md"),
        help="Ruta del archivo Markdown de salida (por defecto: npmplus_sites.md)",
    )
    args = parser.parse_args()

    md = render_markdown(args.db)
    args.output.write_text(md, encoding="utf-8")
    print(f"Generado: {args.output} ({len(md.splitlines())} líneas)")


if __name__ == "__main__":
    main()
