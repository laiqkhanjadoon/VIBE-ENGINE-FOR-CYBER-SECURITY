# VibeEngine CyberPath Arena

A live 3D cybersecurity simulator. It finds weaknesses in a simulated network, races five search algorithms to attack it, replays the attack as a story with success and detection chances, and then defends the network with hill climbing.

Live demo: https://vibeenginecyberpath.vercel.app/

## What it does

You load a simulated network, build your own, or import an Nmap XML scan. The engine finds flaws by matching each machine's services against a vulnerability list and running misconfiguration checks. Every machine gets a risk score and is shown in a 3D scene, with the glow colour going from green to red.

The flaws decide how hard each machine is for an attacker to enter. BFS, DFS, Depth Limited, Bidirectional and A star then search for the attack path on the same network, and you can replay each search machine by machine. In Red vs Blue mode you choose which machines to shield, and a hill climbing defence shows the best possible choice for comparison.

## Features

1. Flaw detection with a built in list of 9 known vulnerabilities and misconfiguration checks such as Telnet, FTP, default passwords, exposed databases, exposed RDP or SMB, old patch levels, admin rights and missing TLS.
2. Risk score from 0 to 10 for every machine, based on the worst flaw, the number of flaws, the network zone and the value of the asset.
3. Live 3D network view with icon badges, zone rings, hover labels, an inspector panel and moving dots along the attack path.
4. Attack tab to run any one algorithm and replay its search, including an A star weight switch (w = 1 or w = 10) and a heuristic admissibility check.
5. Arena tab that races all five algorithms on the same network and compares cost, hops, machines explored and time.
6. Attack story that explains each step with the flaw used, the MITRE ATT&CK tactic, the success chance, the detection chance and the fix.
7. Attack scenarios: external attacker, compromised workstation, insider on an admin machine and backup theft.
8. Red vs Blue mode where you place shields and are scored against the hill climbing defence.
9. Builder tab to add or remove machines and links, import an Nmap XML scan, and save or load a network as JSON.
10. Report tab with a findings table and CSV and JSON downloads.
11. Three practice networks (Small Office, Campus Network and Data Centre) and 12 colour themes.

## How the cost model works

Cost for the attacker to enter a machine is 1 plus (10 minus the ease of the machine) plus any extra link cost. Ease is the severity of the worst flaw on that machine, from 0 to 10, so a machine with a critical flaw is cheap to enter and a clean machine is expensive. A firewall adds 6 to the cost and a shielded machine adds 12.

Attack chances are a simple teaching model. For each step, the chance of success is 0.35 plus 0.06 times ease, and the chance of being detected is 0.03 plus 0.015 times (10 minus ease). Firewalls multiply the success chance by 0.7 and add 0.10 to detection. Shields halve the success chance and add 0.15 to detection. The attacker only wins if every step succeeds and none is detected.

## Algorithms

1. Breadth First Search finds the path with the fewest hops.
2. Depth First Search explores one branch as deep as possible before backing up.
3. Depth Limited Search is recursive DFS with a depth cutoff, and it reports when the limit hides a possible path.
4. Bidirectional Search grows two searches, one from the attacker and one from the target, until they meet.
5. A star Search uses f(n) = g(n) + w times h(n). The heuristic is the fewest hops to the goal times the cheapest single step, which never overestimates, so it is admissible. The admissibility check compares it with the true remaining cost found by Dijkstra from the goal on reversed edges.
6. Hill Climbing picks which machines to shield. The state is a set of shielded machines, a neighbour swaps one machine, and steepest ascent with random restarts avoids getting stuck on a local optimum.

## Tech stack

1. Backend: Python 3 and Flask. All algorithms are written in pure Python.
2. Frontend: HTML, CSS and JavaScript with Three.js for the 3D view.
3. Hosting: Vercel, with Flask detected automatically.

## Project structure

```
app.py                  Flask app and API routes
requirements.txt        Python dependencies
engine/
  graph.py              network model, validation and cost model
  vulns.py              flaw detection and risk scoring
  vulndb.json           list of known vulnerabilities
  search.py             BFS, DFS, DLS, Bidirectional, A star, race
  defence.py            hill climbing defence and choke points
  attack.py             attack story, chances and Red vs Blue
  nmapimport.py         Nmap XML importer
  presets.py            three practice networks
templates/              index.html and workspace.html
public/static/          style.css and app.js
tests/                  unit tests
```

## Run it locally

```
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000 in your browser. The server listens on your own computer only. Debug mode is off unless you set the environment variable VE_DEBUG to 1.

Run the tests:

```
python -m unittest discover -s tests -v
```

## Deploy on Vercel

1. Push this repository to GitHub.
2. Go to https://vercel.com/new and import the repository.
3. Leave the settings as they are and click Deploy.

Flask is detected from requirements.txt and app.py. Static files live in public/static so Vercel can serve them from its CDN. The server keeps no data, because the browser sends the whole network with each request.

## API endpoints

1. `GET /api/health` checks that the server is running.
2. `GET /api/presets` and `GET /api/presets/<key>` list and load the practice networks.
3. `POST /api/analyze` returns flaws, risk scores, costs and choke points.
4. `POST /api/search` runs one algorithm and returns its visit order and path.
5. `POST /api/race` runs all five algorithms and compares them.
6. `POST /api/defend` runs the hill climbing defence.
7. `POST /api/scenarios` lists attack scenarios for a network.
8. `POST /api/attack` returns the attack story and the success chances.
9. `POST /api/redblue` scores your shields against the AI defence.
10. `POST /api/import/nmap` turns an Nmap XML scan into machines.

## Importing an Nmap scan

Create the scan file with a command such as:

```
nmap -sV -oX scan.xml <your target>
```

Then upload scan.xml in the Builder tab. Only scan systems you own or have written permission to test. The importer rejects files over 2 MB and files that contain DOCTYPE or ENTITY declarations.

## Security notes

1. All text from a network is escaped before it is shown on the page.
2. CSV downloads protect against spreadsheet formula tricks.
3. Network size, upload size and the defence search are limited so a request cannot overload the server.
4. Responses carry basic security headers.

## Limitations

1. All networks are invented for teaching. The project does not scan or attack any real system.
2. The success and detection chances come from a simple model and are not real statistics.
3. Check vulnerability IDs and scores against https://nvd.nist.gov before quoting them in a report.

## Lab topics used

Python fundamentals, BFS, DFS, Depth Limited and Bidirectional search, A star search, heuristic admissibility and hill climbing from the Artificial Intelligence Lab.

## Author

Laeeq Ahmed Khan Jadoon & Arwa Noor 
BS Cyber Security
