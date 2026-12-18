"""Flaw detection for the simulated networks.

Three layers: (1) match each service against a local vulnerability list,
(2) run misconfiguration rules, (3) turn findings into a risk score.
Nothing here touches a real network. IDs and scores in vulndb.json should be
double checked against https://nvd.nist.gov before quoting them in a report.
"""
import json
import os
import re
from functools import lru_cache

DB_PATH = os.path.join(os.path.dirname(__file__), "vulndb.json")
EXPOSURE = {"internet": 1.0, "dmz": 0.9, "internal": 0.75, "secure": 0.6}
DB_PORTS = {3306, 5432, 1433, 27017, 6379, 1521}
DB_NAMES = {"mysql", "postgresql", "postgres", "mssql", "mongodb", "redis", "oracle"}


@lru_cache(maxsize=1)
def load_vulndb():
    with open(DB_PATH, encoding="utf-8") as f:
        return json.load(f)


def parse_version(text):
    """'2.4.49' -> (2,4,49), '1.0.1f' -> (1,0,1,6), '9.2p1' -> (9,2,1)."""
    m = re.match(r"\s*(\d+(?:\.\d+)*)(?:([a-z])(\d*))?", str(text or "").lower())
    if not m:
        return None
    nums = [int(x) for x in m.group(1).split(".")]
    if m.group(2):
        nums.append(int(m.group(3)) if m.group(3) else ord(m.group(2)) - 96)
    return tuple(nums)


def version_in_ranges(version, ranges):
    """Empty range list means every version is affected."""
    if not ranges:
        return True
    v = parse_version(version)
    if v is None:
        return False  # cannot tell, so do not raise a false alarm
    return any(parse_version(lo) <= v <= parse_version(hi) for lo, hi in ranges)


def _finding(fid, title, severity, tactic, fix, source, port=None):
    return {"id": fid, "title": title, "severity": float(severity),
            "tactic": tactic, "fix": fix, "source": source, "port": port}


def match_vulns(node):
    """Layer 1: compare every service with the vulnerability list."""
    out = []
    for svc in node["services"]:
        label = f'{svc["product"]} {svc["name"]}'.lower()
        for e in load_vulndb():
            if e["product"] in label and version_in_ranges(svc["version"], e["ranges"]):
                out.append(_finding(e["id"], f'{e["name"]} (port {svc["port"]})', e["severity"],
                                    e["tactic"], e["fix"], "vulnerability", svc["port"]))
    return out


def rule_findings(node):
    """Layer 2: simple misconfiguration checks, no database needed."""
    out, zone = [], node["zone"]
    names = {s["name"] for s in node["services"]}
    ports = {s["port"] for s in node["services"]}
    if "telnet" in names or 23 in ports:
        out.append(_finding("RULE-TELNET", "Telnet enabled (cleartext remote login)", 8.0,
                            "Credential Access", "Disable Telnet and use SSH with keys.", "misconfiguration"))
    if "ftp" in names or 21 in ports:
        out.append(_finding("RULE-FTP", "FTP enabled (cleartext credentials)", 5.5,
                            "Credential Access", "Use SFTP or FTPS instead of plain FTP.", "misconfiguration"))
    if node["default_creds"]:
        out.append(_finding("RULE-DEFCRED", "Default or weak credentials in use", 9.0,
                            "Initial Access", "Change default passwords and enforce a strong password policy.", "misconfiguration"))
    if (names & DB_NAMES or ports & DB_PORTS) and zone in ("internet", "dmz"):
        out.append(_finding("RULE-DBEXPOSED", "Database reachable from an untrusted zone", 8.5,
                            "Initial Access", "Move the database to a secure zone and allow only the app server.", "misconfiguration"))
    if ({3389, 445} & ports or {"rdp", "smb", "microsoft-ds"} & names) and zone in ("internet", "dmz"):
        out.append(_finding("RULE-RDPSMB", "RDP or SMB exposed to an untrusted zone", 8.0,
                            "Lateral Movement", "Block RDP and SMB at the firewall; use a VPN.", "misconfiguration"))
    if node["patch_days"] > 180:
        out.append(_finding("RULE-PATCH180", f'No patches for {node["patch_days"]} days', 7.5,
                            "Initial Access", "Apply pending updates and enable automatic patching.", "misconfiguration"))
    elif node["patch_days"] > 90:
        out.append(_finding("RULE-PATCH90", f'No patches for {node["patch_days"]} days', 6.0,
                            "Initial Access", "Apply pending updates and enable automatic patching.", "misconfiguration"))
    if node["privilege"] == "admin" and zone in ("internet", "dmz") and node["services"]:
        out.append(_finding("RULE-PRIV", "Internet facing service runs with admin rights", 5.0,
                            "Privilege Escalation", "Run services as a low privilege account.", "misconfiguration"))
    if 80 in ports and 443 not in ports and "http" in names:
        out.append(_finding("RULE-NOTLS", "Web traffic sent without TLS", 4.0,
                            "Credential Access", "Enable HTTPS and redirect port 80 to 443.", "misconfiguration"))
    return out


def analyse_node(node):
    found = {f["id"] + str(f["port"]): f for f in match_vulns(node) + rule_findings(node)}
    return sorted(found.values(), key=lambda f: -f["severity"])


def network_findings(nodes, edges):
    """Design flaws that belong to a link, not to one machine."""
    out = []
    for e in edges:
        a, b = nodes[e["source"]], nodes[e["target"]]
        zones = {a["zone"], b["zone"]}
        if "firewall" in (a["type"], b["type"]):
            continue
        if zones in ({"internet", "internal"}, {"internet", "secure"}):
            out.append({"edge": f'{a["id"]}--{b["id"]}', "severity": 9.0, "tactic": "Initial Access",
                        "title": "Internet zone linked straight to an internal zone with no firewall",
                        "fix": "Place a firewall or a DMZ between the internet and internal systems."})
        elif zones == {"dmz", "secure"}:
            out.append({"edge": f'{a["id"]}--{b["id"]}', "severity": 7.0, "tactic": "Lateral Movement",
                        "title": "DMZ linked straight to the secure zone with no firewall",
                        "fix": "Add a filtered hop between the DMZ and the secure zone."})
    return out


def risk_score(node):
    """Layer 3: worst finding, small bonus per extra finding, scaled by exposure, plus asset value."""
    sevs = [f["severity"] for f in node["findings"]]
    if not sevs:
        return 0.0
    base = max(sevs) + 0.3 * min(len(sevs) - 1, 5)
    return round(min(10.0, base * EXPOSURE.get(node["zone"], 0.75) + 0.1 * node["value"]), 1)


def risk_label(score):
    if score >= 9:
        return "critical"
    if score >= 7:
        return "high"
    if score >= 4:
        return "medium"
    return "low" if score > 0 else "none"
