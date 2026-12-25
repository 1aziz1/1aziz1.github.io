# Data projects by Mohamed Aziz Jabari

Live site: https://1aziz1.github.io

| Project | What it shows | Tools |
|---|---|---|
| [What data jobs ask for](hiring-skills) | Which tools are rising or fading in 48,000+ job ads. Updates itself every Monday | Python, SQL, DuckDB, GitHub Actions |
| [Project deadline simulator](project-deadline) | The real chance of finishing on time, and the task to protect first | JavaScript, Monte Carlo |
| [Customer call list](customer-call-list) | Overdue regular customers in 541,909 real sales lines | SQL, DuckDB, Python, JavaScript |
| [Shop assistant](https://1aziz1.github.io/shop-assistant/) | Answers customers on WhatsApp, leaves delicate requests to the owner (demo only) | n8n, AI agent, PostgreSQL |
| [Excel sales dashboard](excel-dashboard) | Four filter cells that drive every chart, on 16,501 real sales | Excel, Python |
| [Staff turnover study](staff-turnover) | What goes with people leaving, compared fairly, and what it costs | Python, pandas |
| [Marketplace warehouse](marketplace-warehouse) | Star schema, data tests, dashboard on 99,441 real orders | SQL, dbt, DuckDB, Python |
| [Football forecast](football-forecast) | Ratings, probability model, honest back-test on 8,808 matches | Python, pandas, SciPy, pytest |
| [Data checker](data-checker) | CSV quality checks that write PostgreSQL cleaning code | JavaScript, PostgreSQL |

The pages are plain HTML files. To open them locally: `python -m http.server`, then visit http://localhost:8000.

## The shield on the home page

An imagined bronze shield in the style of Carthage, Hannibal Barca's city. `shield/make_textures.py` draws the relief as a height map and derives the metal from it. `shield/shield.js` shows it in 3D with three.js. If a device has no 3D, a still picture takes its place.

Credits: symbols from [game-icons.net](https://game-icons.net) by Delapouite, Lorc and contributors (CC BY 3.0), [three.js](https://threejs.org) (MIT), Punic letters from Noto Sans Phoenician (OFL).
