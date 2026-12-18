# VibeEngine CyberPath Arena

Simulated network attack and defence lab (AI course project). Python and Flask backend, Three.js 3D frontend.

## About

VibeEngine CyberPath Arena is an AI lab project that combines graph search with cybersecurity. You load a simulated network (or build your own, or import an Nmap XML scan), and the engine finds weaknesses by matching each machine's services against a vulnerability list and running misconfiguration checks. Every machine gets a risk score and is shown in a live 3D scene, coloured from green to red.

The weaknesses decide how hard each machine is for an attacker to enter. Five search algorithms (BFS, DFS, Depth Limited, Bidirectional and A star) race on the same network and can be replayed node by node. The attack story shows each step with the flaw used, the MITRE ATT&CK tactic, the success chance and the chance of being detected. In Red vs Blue mode you choose which machines to shield, and a hill climbing defence with random restarts shows the best choice for comparison.

Lab topics used: BFS (Lab 4), DFS (Lab 5), Depth Limited and Bidirectional (Lab 6), A star (Lab 7), heuristic admissibility (Lab 9), hill climbing (Lab 10).

## Run

`pip install -r requirements.txt`, then `python app.py`, then open http://127.0.0.1:5000
Tests: `python -m unittest discover -s tests -v`
The 3D scene loads Three.js from cdnjs, so the browser needs internet access.
All networks are invented. Nothing here scans or attacks a real system.

Tabs: Attack (search replay and attack story), Arena (five algorithm race), Red vs Blue (you shield, hill climbing compares), Builder (edit machines and links, Nmap XML import, save and load JSON), Report (findings table, CSV and JSON download).

Deploy on Vercel: push to GitHub, import the repo at vercel.com/new. Flask is detected automatically from requirements.txt and app.py.
Static files live in public/static (Vercel serves public/ from its CDN; Flask serves the same folder locally).

## Git files

The zip contains `.gitignore` and `.gitattributes`. Some tools hide or rename files that start with a dot, so visible copies named `_gitignore` and `_gitattributes` are included too. If `.gitignore` is missing after you unzip, rename `_gitignore` to `.gitignore` (in a terminal: `ren _gitignore .gitignore`) and do the same for `_gitattributes`. Delete the underscore copies afterwards.
