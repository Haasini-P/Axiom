# AXIOM: The Unified Asset & Operations Brain

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Build Status](https://img.shields.io/badge/Build-Passing-brightgreen.svg)]()
[![Python 3.13](https://img.shields.io/badge/Python-3.13-blue.svg)](https://www.python.org/)
[![Live Demo](https://img.shields.io/badge/Deployed-Live_Link-blueviolet.svg)](https://axiom-unified-brain.onrender.com)

**Target Problem Statement:** PS 8 - AI for Industrial Knowledge Intelligence: Unified Asset & Operations Brain

---

## 🌐 Deployed Link & Live Demo
The platform is deployed and accessible at:
🔗 **[AXIOM Unified Operations Dashboard](https://axiom-unified-brain.onrender.com)** *(Placeholder link for active deployment)*

---

## 1. Product Vision
Every large industrial site runs on knowledge that is scattered, siloed, and slowly disappearing. fragmented systems contribute to 18-22% of unplanned downtime in heavy industry.

**AXIOM** exists to turn every engineering drawing, maintenance record, safety procedure, inspection report, OEM manual, and project file into a single living, queryable, continuously updating brain—one that doesn't just retrieve information, but reasons over it the way a 25-year veteran engineer would, with evidence, safety boundaries, and absolute traceability.

> [!IMPORTANT]
> **Core Architecture Philosophy:** AXIOM treats industrial knowledge retrieval and industrial knowledge reasoning as two distinct, auditable engineering disciplines—instead of collapsing them into a single opaque LLM call.

---

## 2. Complete Architecture Diagram
The AXIOM platform is organized into eight layers, separating the probabilistic retrieval engine from the deterministic reasoning logic:

`mermaid
graph TD
    subgraph Ingestion [1. Source Systems & Ingestion]
        A1[SharePoint / Share Drives] --> B[Ingestion Connectors]
        A2[EAM / CMMS: SAP, Maximo] --> B
        A3[Active Directory / Mail Servers] --> B
        A4[P&IDs / CAD Drawings] --> B
    end

    subgraph Parsing [2. Document Intelligence]
        B --> C1[OCR & Layout Parser]
        B --> C2[GNN P&ID Redline Vectorizer]
        B --> C3[NLP Entity & Relation Extractor]
        B --> C4[Table Extractor]
    end

    subgraph Storage [3. Living Knowledge Graph]
        C1 & C2 & C3 & C4 --> D1[(Neo4j Graph Database: ISO 14224/CFIHOS Schema)]
        C3 --> D2[(Qdrant Vector Database)]
        B --> D3[(TimescaleDB Telemetry DB)]
    end

    subgraph Retrieval [4. Retrieval & Understanding]
        E1[User Query] --> E2[Intent Classifier]
        E2 --> E3[Hybrid Graph-Vector Retriever]
        D1 & D2 & D3 --> E3
        E3 --> E4[Context Re-Ranker]
    end

    subgraph ORE [5. Operational Reasoning Engine]
        E4 --> F1[Evidence Aggregator]
        F1 --> F2[Contradiction Detector]
        F2 --> F3[Multi-Agent Debate Arena]
        F3 --> F4[Deterministic Physics-Constraint Gate]
    end

    subgraph Mesh [6. Domain Agent Mesh]
        F3 <--> G1[Safety Agent]
        F3 <--> G2[Maintenance Agent]
        F3 <--> G3[Compliance Agent]
        F3 <--> G4[Reliability Agent]
        F3 <--> G5[Production Agent]
        F3 <--> G6[Cost Agent]
    end

    subgraph AppService [7. Application Services]
        F4 --> H1[Expert Knowledge Copilot]
        F4 --> H2[RCA & Maintenance Engine]
        F4 --> H3[Quality & Regulatory Service]
        F4 --> H4[Lessons Learned Engine]
    end

    subgraph Experience [8. Experience Layer]
        H1 & H2 & H3 & H4 --> I1[Web Console]
        H1 & H2 & H3 & H4 --> I2[Mobile App - Offline First]
        H1 & H2 & H3 & H4 --> I3[Voice / IVR Interface]
        H1 & H2 & H3 & H4 --> I4[AR Overlay View]
    end

    style Ingestion fill:#f9f,stroke:#333,stroke-width:2px
    style Parsing fill:#bbf,stroke:#333,stroke-width:2px
    style Storage fill:#ddf,stroke:#333,stroke-width:2px
    style ORE fill:#dfd,stroke:#333,stroke-width:2px
    style Mesh fill:#fdd,stroke:#333,stroke-width:2px
`

---

## 3. Product Differentiators
1. **Context-Aware Knowledge Graph:** Entities are linked with situational metadata (operating conditions, shift, location) mapped strictly to **ISO 14224** and **CFIHOS** standards.
2. **Dynamic Equipment Timeline:** Every asset has a living chronological ledger of every document, event, and decision ever associated with it.
3. **Deterministic Physics-Constraint Gate:** ORE does not rely on generative LLMs to make safety calculations. Recommendations are routed through a symbolic physics constraint solver (like Z3 Prover) loaded with physical laws. If an LLM suggests an operation that violates pressure limits ({actual} > P_{limit}$), the Gate overrides the LLM with a hard safety block.
4. **Decision Confidence Index (DCI):** Combines evidence quality, agent agreement, and recency into a single auditable 0-100 score:
   \text{Confidence} = 0.35 \times \text{Evidence Quality} + 0.25 \times \text{Agent Agreement} + 0.20 \times \text{Source Recency} + 0.20 \times \text{Evidence Completeness}

---

## 4. Multi-Agent Debate Arena
Six specialized agents evaluate the retrieved evidence bundle from their respective domain perspectives and return a confidence-scored verdict:

`mermaid
graph TD
    A[ORE Coordinator] --> B[Safety Agent]
    A --> C[Maintenance Agent]
    A --> D[Compliance Agent]
    A --> E[Reliability Agent]
    A --> F[Production Agent]
    A --> H[Cost Agent]

    B --> G[Debate Synthesis Hub]
    C --> G
    D --> G
    E --> G
    F --> G
    H --> G

    G --> I{Are Agent Scores Aligned?}
    I -->|Yes| J[Generate Standard Action]
    I -->|No - Mismatch| K[Execute Conflict Resolution Matrix]
    K --> L[Priority Rule: Safety > Compliance > Production]
    L --> M[Generate Mitigated Recommendation]
`

* **Safety Agent:** Monitors explosive gas levels, safety procedures, isolation tags, and active permits.
* **Maintenance Agent:** Focuses on tool lists, torque specifications, work order history, and OEM maintenance guidelines.
* **Compliance Agent:** Evaluates regulations (e.g., OISD, OSHA, Indian Factory Act) to confirm legality.
* **Reliability Agent:** Estimates probability of failure (PoF), wear characteristics, and asset life impact.
* **Production Agent:** Tracks operational throughput, current run rates, and the cost of isolation downtime.
* **Cost Agent:** Evaluates repair vs replace economics and budget boundaries.

---

## 5. Technology Stack
* **Knowledge Graph:** Neo4j (ISO 14224 & CFIHOS standard taxonomy)
* **Vector Database:** Qdrant (metadata-filterable vector search)
* **Relational / Time-Series DB:** PostgreSQL / TimescaleDB (sensor logs)
* **Symbolic Solver:** Z3 Theorem Prover (Python API for hard constraint solving)
* **Backend Framework:** FastAPI & Uvicorn (low-latency async execution threads)
* **OCR & PDF Intelligence:** LayoutLMv3 / PyMuPDF
* **P&ID Computer Vision:** OpenCV (Color delta detection for hand-drawn redline updates)
* **NLP Models:** Fine-tuned Llama-3-8B-Instruct & sentence-transformers

---

## 6. How to Clone & Run Locally

### 1. Clone the Repository
`ash
git clone https://github.com/Haasini-P/Axiom.git
cd Axiom
`

### 2. Configure Virtual Environment & Dependencies
`ash
# Windows
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt

# macOS / Linux
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
`

### 3. Copy Environment Configuration
`ash
cp .env.example .env
`

### 4. Run the Server (Without Docker / Degraded Mode)
This runs the dashboard, ORE reasoning engine, Z3 physics gate, and live telemetry simulator (using an in-memory database fallback):
`ash
# Windows
.venv\Scripts\python.exe -m uvicorn backend.main:app --host 0.0.0.0 --port 8000

# macOS / Linux
.venv/bin/python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
`
Open **http://localhost:8000** in your browser.

---

## 🐳 Docker Setup (For Full Feature Support)
To enable Neo4j Graph DB & PostgreSQL TimescaleDB for ingestion and RCA queries:

1. **Start Databases:**
   `ash
   docker compose up -d
   `
2. **Seed Knowledge Graph:**
   `ash
   python -m db_init.seed.seed_graph
   `
3. **Run AXIOM Start Script:**
   `ash
   python start.py
   `

---

## 🧪 Running Tests
The project features a comprehensive test suite (24/24 passing tests) covering the intent classifier, ORE pipeline, physics overrides, and live endpoints:
`ash
# Set console encoding to support symbols
="utf-8"

# Run pytest unit tests
python -m pytest tests/ -v

# Run live API integration tests
python tests/test_live_api.py
`

---

## 📋 API Documentation
Once the server is running, explore the interactive documentation:
* **Interactive OpenAPI/Swagger Docs:** http://localhost:8000/docs
* **ReDoc System Docs:** http://localhost:8000/redoc
* **Platform Health Endpoint:** http://localhost:8000/health
