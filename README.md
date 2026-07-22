# AXIOM

### The Unified Asset Intelligence & Reasoning Platform

### Transforming Raw Industrial Knowledge into Trusted, Explainable Decisions

### Industrial Knowledge Intelligence Platform

**Knowledge before Generation • Evidence before Recommendation • Reasoning before Decision**

# Problem

Industrial enterprises generate enormous amounts of operational knowledge every day.

- 📄 OEM Manuals
- 🏭 P&ID Drawings
- 📋 SOPs & Work Instructions
- 🛠 Maintenance Logs
- 📧 Emails & Service Tickets
- 📊 Sensor & IoT Data
- 📑 Inspection Reports
- 👷 Tribal Knowledge

Although this information exists, it remains scattered across disconnected systems.

During equipment failures, engineers spend valuable time **searching documents instead of solving problems.**

Traditional AI assistants retrieve documents.

**AXIOM reasons over connected industrial knowledge.**

---

# What is AXIOM?

AXIOM is an **Industrial Knowledge Intelligence Platform** that transforms fragmented industrial knowledge into trusted, explainable operational decisions.

Unlike traditional Retrieval-Augmented Generation (RAG) systems, AXIOM separates **knowledge retrieval** from **operational reasoning** through its Operational Reasoning Engine (ORE).

The platform combines:

- Living Industrial Knowledge Graph
- Hybrid Retrieval Engine
- Multi-Agent Reasoning
- Explainable AI
- Root Cause Analysis
- Confidence-based Decision Making

to deliver recommendations engineers can understand and trust.

---

# Architecture

<div align="center">

<img src="assets/architecture.png" width="100%">

</div>

---

# How AXIOM Works

```text
Industrial Documents
        │
        ▼
Document Intelligence
        │
        ▼
Living Knowledge Graph
        │
        ▼
Hybrid Retrieval Engine
        │
        ▼
Operational Reasoning Engine (ORE)
        │
        ▼
Multi-Agent Collaboration
        │
        ▼
Engineering Validation
        │
        ▼
Confidence Scoring
        │
        ▼
Explainable Decision Package
```

---

# Core Capabilities

## 📄 Intelligent Document Processing

- OCR
- Layout Understanding
- Entity Extraction
- Relationship Extraction
- Table Extraction
- Metadata Processing

---

## 🧠 Living Industrial Knowledge Graph

Automatically connects

- Equipment
- Components
- Engineers
- Failures
- Maintenance
- SOPs
- Operational Events

creating a continuously evolving industrial knowledge network.

---

## 🔍 Hybrid Retrieval Engine

Instead of relying only on semantic search, AXIOM combines

- Graph Traversal
- Vector Similarity Search
- Context Ranking
- Evidence Selection

ensuring only relevant and grounded information reaches the reasoning engine.

---

## ⚙ Operational Reasoning Engine (ORE)

The intelligence core of AXIOM.

ORE performs

- Evidence Collection
- Contradiction Detection
- Multi-Agent Debate
- Engineering Rule Validation
- Confidence Assessment
- Explainable Decision Generation

---

## 🤖 Domain Agent Mesh

Independent expert agents collaborate before making recommendations.

Current agents include

- 🛡 Safety Agent
- ⚙ Maintenance Agent
- 📈 Reliability Agent
- 📜 Compliance Agent
- 🏭 Production Agent
- 💰 Cost Agent

Rather than averaging opinions, AXIOM explicitly models disagreements before generating a final recommendation.

---

## 📊 Explainable Decision Package

Every recommendation contains

- Recommendation
- Confidence Score
- Supporting Evidence
- Source Citations
- Root Cause Analysis
- Knowledge Graph Context
- Timeline Visualization

---

# Why AXIOM?

## Traditional Industrial AI

```text
Documents
      │
Vector Search
      │
LLM
      │
Answer
```

## AXIOM

```text
Industrial Knowledge
         │
Knowledge Graph
         │
Hybrid Retrieval
         │
Operational Reasoning Engine
         │
Multi-Agent Validation
         │
Engineering Rules
         │
Explainable Recommendation
```

---

# REST API

AXIOM exposes a production-ready REST API built using **FastAPI**.

## API Documentation

```
http://localhost:8000/docs
```

## OpenAPI

```
http://localhost:8000/openapi.json
```

---

## Document APIs

| Method | Endpoint | Description |
|---------|----------|-------------|
| POST | `/api/v1/documents/ingest` | Upload industrial documents |
| GET | `/api/v1/documents/status/{doc_id}` | Processing status |

---

## Operational Reasoning

| Method | Endpoint | Description |
|---------|----------|-------------|
| POST | `/api/v1/reasoning/query` | Explainable industrial reasoning |

---

## Root Cause Analysis

| Method | Endpoint | Description |
|---------|----------|-------------|
| POST | `/api/v1/rca/simulate` | AI-assisted RCA simulation |

---

## Knowledge Graph

| Method | Endpoint | Description |
|---------|----------|-------------|
| GET | `/api/v1/graph/stats` | Knowledge Graph Statistics |
| GET | `/api/v1/graph/equipment` | Equipment List |
| GET | `/api/v1/graph/equipment/{tag}` | Equipment Details |
| GET | `/api/v1/graph/contradictions` | Engineering Contradictions |
| GET | `/api/v1/timeline/{tag}` | Equipment Timeline |

---

## Telemetry

| Method | Endpoint | Description |
|---------|----------|-------------|
| GET | `/api/v1/telemetry/latest` | Latest Sensor Values |

---

## System

| Method | Endpoint |
|---------|----------|
| GET | `/` |
| GET | `/health` |

---

# Example Query

```json
{
    "question":"Why did Pump P-2101 fail?"
}
```

---

# Example Response

```json
{
  "recommendation":"Bearing degradation detected.",
  "confidence":0.96,
  "citations":[
      "Maintenance Report 2024",
      "OEM Manual Section 5"
  ],
  "supporting_evidence":[...]
}
```

---

# Technology Stack

| Layer | Technology |
|--------|------------|
| Frontend | React.js, Tailwind CSS |
| Backend | FastAPI |
| Programming | Python |
| AI Framework | LangGraph |
| Knowledge Graph | Neo4j |
| Vector Store | pgvector |
| Database | PostgreSQL |
| Time-series | TimescaleDB |
| OCR | LayoutLM |
| Visualization | React Flow |

---

# Repository Structure

```text
AXIOM/

frontend/
backend/
agents/
api/
graph/
database/
assets/
docs/
README.md
requirements.txt
```

---

# Future Roadmap

- ✅ Intelligent Document Processing
- ✅ Knowledge Graph Construction
- ✅ Hybrid Retrieval
- ✅ Operational Reasoning Engine
- ✅ Multi-Agent Decision Support
- ✅ Explainable AI
- ⏳ IoT Integration
- ⏳ Digital Twin Support
- ⏳ SAP PM Integration
- ⏳ SCADA Connectivity
- ⏳ Predictive Maintenance

---

# Demo

### Live Prototype

## 🎥 Live Demo

[![AXIOM Demo](https://img.youtube.com/vi/J76v7xtRdTE/maxresdefault.jpg)](https://youtu.be/J76v7xtRdTE)

---

# Developed By

## Haasini Palagiri

**AI Engineer • Full Stack Developer • System Architect**

Designed and developed AXIOM end-to-end, including:

- System Architecture
- Frontend Development
- Backend Development
- FastAPI REST APIs
- Operational Reasoning Engine (ORE)
- Knowledge Graph Design
- AI Agent Orchestration
- Explainable AI Pipeline
- Dashboard Design
- Root Cause Analysis Engine

---

# Core Philosophy

> Knowledge before Generation

> Evidence before Recommendation

> Reasoning before Decision

> Explainability before Automation

> Trust before Intelligence

---

Made with ❤️ by **Haasini Palagiri**

</div>
