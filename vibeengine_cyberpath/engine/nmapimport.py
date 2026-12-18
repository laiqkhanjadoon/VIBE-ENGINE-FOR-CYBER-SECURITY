"""Turn an Nmap XML scan into network nodes (nmap -sV -oX scan.xml <target>).
Only scan machines you own or have written permission to test."""
import re
import xml.etree.ElementTree as ET

MAX_BYTES, MAX_HOSTS = 2 * 1024 * 1024, 60
DB_NAMES = {"mysql", "postgresql", "mssql", "mongodb", "redis", "oracle"}


def _guess_type(names, ports, os_name):
    if names & DB_NAMES:
        return "database"
    if {3389, 445} & ports and "windows" in os_name.lower():
        return "workstation"
    return "server"


def parse_nmap_xml(text, zone="internal"):
    if len(text.encode("utf-8", "ignore")) > MAX_BYTES:
        return {"ok": False, "error": "Scan file is larger than 2 MB."}
    if re.search(r"<!(DOCTYPE|ENTITY)", text, re.I):  # blocks entity expansion tricks
        return {"ok": False, "error": "DOCTYPE and ENTITY declarations are not allowed."}
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        return {"ok": False, "error": "That file is not valid XML."}
    if root.tag != "nmaprun":
        return {"ok": False, "error": "This is not an Nmap XML scan (missing nmaprun)."}
    nodes, edges = [], []
    for host in root.findall("host")[:MAX_HOSTS]:
        status = host.find("status")
        if status is not None and status.get("state") != "up":
            continue
        addrs = host.findall("address")
        ip = next((a.get("addr") for a in addrs if a.get("addrtype") == "ipv4"),
                  addrs[0].get("addr") if addrs else "")
        if not ip:
            continue
        hn = host.find("hostnames/hostname")
        osm = host.find("os/osmatch")
        os_name = osm.get("name", "")[:40] if osm is not None else ""
        services = []
        for p in host.findall("ports/port"):
            st, sv = p.find("state"), p.find("service")
            if st is None or st.get("state") != "open":
                continue
            services.append({"port": int(p.get("portid", 0)),
                             "name": (sv.get("name", "") if sv is not None else "").lower(),
                             "product": sv.get("product", "") if sv is not None else "",
                             "version": sv.get("version", "") if sv is not None else ""})
        names, ports = {s["name"] for s in services}, {s["port"] for s in services}
        ntype = _guess_type(names, ports, os_name)
        nid = "nm_" + re.sub(r"[^A-Za-z0-9]", "_", ip)
        nodes.append({"id": nid, "label": (hn.get("name") if hn is not None else ip)[:40], "type": ntype,
                      "zone": zone, "os": os_name, "services": services[:20],
                      "value": 8 if ntype == "database" else 5, "patch_days": 0,
                      "default_creds": False, "privilege": "user"})
    if not nodes:
        return {"ok": False, "error": "No live hosts were found in that scan."}
    nodes.append({"id": "nm_switch", "label": "Imported Switch", "type": "switch", "zone": zone,
                  "os": "", "services": [], "value": 3, "patch_days": 0, "default_creds": False, "privilege": "user"})
    edges = [{"source": n["id"], "target": "nm_switch", "extra": 0} for n in nodes if n["id"] != "nm_switch"]
    return {"ok": True, "nodes": nodes, "edges": edges, "hosts": len(nodes) - 1,
            "note": "Hosts are joined to one switch. Edit the links in the Builder to match the real topology."}
