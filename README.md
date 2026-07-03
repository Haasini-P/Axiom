# AXIOM — The Unified Asset & Operations Brain
> Industrial Knowledge Intelligence Platform

## Clone & Run in 3 Steps

### Step 1 — Clone
```bash
git clone https://github.com/Haasini-P/Axiom.git
cd Axiom
```

### Step 2 — Create virtual environment & install dependencies
```bash
# Windows
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt

# macOS / Linux
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Step 3 — Run the server
```bash
# Windows
.venv\Scripts\python.exe -m uvicorn backend.main:app --host 0.0.0.0 --port 8000

# macOS / Linux
.venv/bin/python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

Open http://localhost:8000 in your browser.

---

## Access Points

| URL | Description |
|-----|-------------|
| http://localhost:8000 | AXIOM Dashboard |
| http://localhost:8000/docs | Interactive API Docs (Swagger) |
| http://localhost:8000/health | Service health check |
| http://localhost:8000/api/v1/telemetry/latest | Live sensor readings |
| http://localhost:7474 | Neo4j Browser (requires Docker) |

---

## Full Setup (with Databases)

For full functionality including graph queries, RCA, and document ingestion:

### Prerequisites
- Docker Desktop (https://docker.com)
- Python 3.10+

### Run with Docker
```bash
# 1. Start Neo4j + TimescaleDB
docker compose up -d

# 2. Wait ~30s for databases to initialise, then seed the knowledge graph
python -m db_init.seed.seed_graph

# 3. Launch the server
python start.py --no-deps-check
```

### OR use the all-in-one start script
```bash
python start.py
```

---

## Without Docker (Degraded Mode)

Works without Docker — telemetry, ORE reasoning engine, and the frontend run fully.
Only graph queries and document ingestion require Neo4j.

```bash
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

Service status in degraded mode:
- [OK] Frontend dashboard
- [OK] Telemetry simulator (8 live SCADA sensors)
- [OK] ORE reasoning engine + 6-agent debate
- [OK] Physics Gate (Z3 constraint solver)
- [OFF] Neo4j graph queries (needs Docker)
- [OFF] Document ingestion (needs Neo4j)

---

## Run Tests

```bash
# Full test suite (24 tests — no Docker required)
python -m pytest tests/ -v

# Or run the live API integration tests
python tests/test_live_api.py
```

---

## Create a .env File

Copy and fill in credentials (required for database connectivity):
```bash
cp .env.example .env   # or create manually
```

Contents of .env:
```
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=axiom_pass_2024

POSTGRES_HOST=localhost
POSTGRES_PORT=5433
POSTGRES_USER=axiom
POSTGRES_PASSWORD=axiom_pass_2024
POSTGRES_DB=axiom_db

BACKEND_HOST=0.0.0.0
BACKEND_PORT=8000
TELEMETRY_ENABLED=true
TELEMETRY_INTERVAL_SEC=5
```

---

## Project Structure

```
axiom-core/
+-- backend/
|   +-- main.py                    # FastAPI app entry point
|   +-- config.py                  # Pydantic settings
|   +-- reasoning/
|   |   +-- ore_engine.py          # Orchestrator
|   |   +-- debate_arena.py        # 6-agent debate loop
|   |   +-- physics_gate.py        # Z3 constraint solver
|   |   +-- confidence.py          # DCI confidence formula
|   |   +-- agents/                # safety, compliance, maintenance...
|   +-- retrieval/
|   |   +-- neo4j_driver.py        # Graph DB driver
|   |   +-- vector_store.py        # pgvector semantic search
|   |   +-- intent_classifier.py   # Query intent + tag extraction
|   |   +-- hybrid_retriever.py    # Graph + vector fusion
|   +-- ingestion/
|   |   +-- pdf_parser.py          # PyMuPDF document parser
|   |   +-- entity_extractor.py    # NLP entity extraction
|   |   +-- redline_detector.py    # OpenCV P&ID redline detection
|   +-- simulators/
|   |   +-- telemetry_generator.py # SCADA sensor simulator
|   +-- routers/                   # FastAPI route handlers
+-- frontend/
|   +-- index.html                 # Dashboard
|   +-- app.js                     # Dashboard JS
|   +-- styles.css                 # Styles
+-- db_init/
|   +-- postgres/init.sql          # TimescaleDB + pgvector schema
|   +-- neo4j/init.cypher          # Graph constraints
|   +-- seed/seed_graph.py         # Knowledge graph seeder
+-- tests/
|   +-- test_live_api.py           # 24 integration tests
|   +-- test_ore_debate.py         # ORE unit tests
|   +-- test_physics_gate.py       # Z3 gate unit tests
+-- docker-compose.yml             # Neo4j + TimescaleDB
+-- requirements.txt
+-- start.py                       # One-command launcher
```

---

## Demo Queries (after full setup with Neo4j)

POST /api/v1/reasoning/query:
- "Can we safely start hot work near gas detector GD-2201?"
- "Why did Pump 12-P-101A trip twice this month?"
- "What is the maintenance history of compressor 12-K-401?"

POST /api/v1/rca/simulate:
- equipment_tag: "12-P-101A"
- counterfactual: "What if the bearing had been replaced at last inspection?"
