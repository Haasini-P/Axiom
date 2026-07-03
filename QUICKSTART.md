## AXIOM — Quick Start

### 1. Prerequisites
- Docker Desktop (running)
- Python 3.10+

### 2. One-Command Start
```powershell
cd axiom-core
pip install -r requirements.txt
python start.py
```

### 3. Manual Start (step by step)
```powershell
# Start databases
docker compose up -d

# Seed knowledge graph (wait ~30s for Neo4j first)
python -m db_init.seed.seed_graph

# Launch API server
python -m uvicorn backend.main:app --reload --port 8000
```

### 4. Access
| URL | Description |
|-----|-------------|
| http://localhost:8000 | AXIOM Dashboard |
| http://localhost:8000/docs | Interactive API Docs |
| http://localhost:8000/health | Service Health Check |
| http://localhost:7474 | Neo4j Browser |

### 5. Run Tests
```powershell
python -m pytest tests/ -v
```

### 6. Demo Queries (Expert Copilot)
- "Can we safely isolate 12-V-102 and start hot work right now?"
- "Why did Pump 12-P-101A trip twice this month?"
- "What is the maintenance history of compressor 12-K-401?"
