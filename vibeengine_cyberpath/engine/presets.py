"""Three ready made simulated networks (all data is invented for the lab)."""


def N(i, label, typ, zone, os="Linux", svcs=(), value=5, patch=0, creds=False, priv="user"):
    return {"id": i, "label": label, "type": typ, "zone": zone, "os": os,
            "services": [{"port": p, "name": n, "product": pr, "version": v} for p, n, pr, v in svcs],
            "value": value, "patch_days": patch, "default_creds": creds, "privilege": priv}


def E(a, b, extra=0):
    return {"source": a, "target": b, "extra": extra}


SMALL_OFFICE = {
    "nodes": [
        N("internet", "Internet", "internet", "internet", "n/a", value=1),
        N("fw", "Edge Firewall", "firewall", "dmz", "Appliance", [(443, "https", "pfSense UI", "2.7")], 6),
        N("web", "Web Server", "server", "dmz", "Linux", [(80, "http", "Apache httpd", "2.4.49"), (22, "ssh", "OpenSSH", "8.9p1")], 6, 220, priv="admin"),
        N("mail", "Mail Server", "server", "dmz", "Linux", [(25, "smtp", "Postfix", "3.4.13"), (110, "pop3", "Dovecot", "2.3.7")], 5, 100),
        N("router", "Core Router", "router", "internal", "IOS", [(23, "telnet", "Cisco IOS", "12.4"), (22, "ssh", "Cisco SSH", "1.99")], 6),
        N("ws1", "Reception PC", "workstation", "internal", "Windows 10", [(3389, "rdp", "Microsoft RDP", "10.0")], 3, 150),
        N("ws2", "Accounts PC", "workstation", "internal", "Windows 7", [(445, "smb", "SMBv1", "1.0")], 5, 400),
        N("file", "File Server", "server", "internal", "Linux", [(445, "smb", "Samba", "4.5.2")], 7, 60),
        N("app", "App Server", "server", "internal", "Linux", [(8080, "http", "Apache Tomcat", "9.0.20"), (22, "ssh", "OpenSSH", "9.2p1")], 7, 30),
        N("admin", "Admin PC", "workstation", "internal", "Windows 11", [(3389, "rdp", "Microsoft RDP", "10.0")], 8, creds=True, priv="admin"),
        N("backup", "Backup Server", "server", "secure", "Linux", [(21, "ftp", "vsftpd", "2.3.4")], 8, 365),
        N("db", "Customer Database", "database", "secure", "Linux", [(3306, "mysql", "MySQL", "8.0.36")], 10, 20),
    ],
    "edges": [E("internet", "fw"), E("fw", "web"), E("fw", "mail"), E("fw", "router"), E("web", "app", 3),
              E("router", "ws1"), E("router", "ws2"), E("router", "file"), E("router", "app"), E("router", "admin"),
              E("file", "backup"), E("app", "db"), E("backup", "db"), E("admin", "db", 2)],
}

CAMPUS = {
    "nodes": [
        N("internet", "Internet", "internet", "internet", "n/a", value=1),
        N("fw", "Campus Firewall", "firewall", "dmz", "Appliance", [(443, "https", "FortiOS UI", "7.0")], 6),
        N("portal", "Student Portal", "server", "dmz", "Linux", [(80, "http", "Apache httpd", "2.4.49"), (3306, "mysql", "MySQL", "5.7.30")], 6, 250),
        N("mail", "Mail Gateway", "server", "dmz", "Linux", [(25, "smtp", "Exim", "4.94")], 5, 60),
        N("core", "Core Switch", "switch", "internal", "Appliance", [], 5),
        N("wifi", "WiFi Controller", "router", "internal", "Appliance", [(443, "https", "Controller UI", "8.5")], 5, creds=True),
        N("cctv", "CCTV Recorder", "iot", "internal", "Embedded", [(23, "telnet", "BusyBox telnetd", "1.2")], 3, creds=True),
        N("lab1", "Lab PC 1", "workstation", "internal", "Windows 7", [(445, "smb", "SMBv1", "1.0")], 3, 300),
        N("lab2", "Lab PC 2", "workstation", "internal", "Windows 10", [(3389, "rdp", "Microsoft RDP", "10.0")], 3, 40),
        N("staff", "Staff PC", "workstation", "internal", "Windows 11", [], 4, 20),
        N("lms", "LMS Server", "server", "internal", "Linux", [(8080, "http", "Apache Tomcat", "9.0.30"), (22, "ssh", "OpenSSH", "8.9p1")], 7, 45),
        N("adminsrv", "Admin Server", "server", "internal", "Linux", [(8080, "http", "Apache Struts", "2.3.20")], 8, 120, priv="admin"),
        N("records", "Records Server", "server", "secure", "Linux", [(443, "https", "OpenSSL", "1.0.1e")], 9, 200),
        N("findb", "Finance Database", "database", "secure", "Linux", [(3306, "mysql", "MySQL", "8.0.36")], 10, 15),
    ],
    "edges": [E("internet", "fw"), E("fw", "portal"), E("fw", "mail"), E("fw", "core"), E("core", "wifi"),
              E("core", "cctv"), E("core", "lab1"), E("core", "lab2"), E("core", "staff"), E("core", "lms"),
              E("core", "adminsrv"), E("lab1", "lab2"), E("wifi", "staff"), E("adminsrv", "records", 1),
              E("adminsrv", "findb", 2), E("records", "findb")],
}

DATA_CENTRE = {
    "nodes": [
        N("internet", "Internet", "internet", "internet", "n/a", value=1),
        N("waf", "WAF Firewall", "firewall", "dmz", "Appliance", [(443, "https", "WAF UI", "3.1")], 6),
        N("lb", "Load Balancer", "router", "dmz", "Linux", [(443, "https", "HAProxy", "2.4")], 5),
        N("web1", "Web Node 1", "server", "dmz", "Linux", [(443, "https", "nginx", "1.24")], 5, 20),
        N("web2", "Web Node 2", "server", "dmz", "Linux", [(8080, "http", "Apache Log4j", "2.14.0")], 5, 120),
        N("api", "API Server", "server", "internal", "Linux", [(8080, "http", "Apache Tomcat", "9.0.12")], 7, 50),
        N("cache", "Cache Node", "server", "internal", "Linux", [(6379, "redis", "Redis", "6.0")], 4, 200),
        N("jump", "Jump Host", "server", "internal", "Linux", [(22, "ssh", "OpenSSH", "9.2p1")], 6, 30, priv="admin"),
        N("ci", "CI Server", "server", "internal", "Linux", [(8080, "http", "Jenkins", "2.300")], 6, 320, creds=True),
        N("monitor", "Monitoring", "server", "internal", "Linux", [(3000, "http", "Dashboard", "9.1")], 4, 80),
        N("dbp", "Primary Database", "database", "secure", "Linux", [(3306, "mysql", "MySQL", "8.0.36")], 10, 10),
        N("dbr", "Replica Database", "database", "secure", "Linux", [(3306, "mysql", "MySQL", "8.0.30")], 9, 140),
        N("vault", "Secrets Vault", "server", "secure", "Linux", [(8200, "https", "Vault", "1.15")], 10, 10),
        N("backup", "Backup Node", "server", "secure", "Linux", [(21, "ftp", "vsftpd", "2.3.4")], 7, 365),
    ],
    "edges": [E("internet", "waf"), E("waf", "lb"), E("waf", "jump", 5), E("lb", "web1"), E("lb", "web2"),
              E("web1", "api"), E("web2", "api"), E("web2", "cache", 1), E("api", "cache"), E("api", "dbp"),
              E("api", "vault", 3), E("ci", "api"), E("ci", "dbr"), E("ci", "backup"), E("jump", "ci"),
              E("jump", "monitor"), E("jump", "dbp", 4), E("monitor", "web1"), E("dbp", "dbr"), E("dbp", "backup")],
}

PRESETS = {
    "small_office": {"name": "Small Office", "description": "12 machines, classic DMZ design with several old systems.", "network": SMALL_OFFICE},
    "campus": {"name": "Campus Network", "description": "14 machines, flat internal zone, IoT devices and old lab PCs.", "network": CAMPUS},
    "data_centre": {"name": "Data Centre", "description": "14 machines, web tier, API tier and a secure data tier.", "network": DATA_CENTRE},
}
