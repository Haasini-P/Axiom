<div align="center">

# AXIOM
### The Unified Asset Intelligence & Reasoning Platform

#### Transforming Raw Industrial Data into Trusted, Explainable Decisions

### Industrial Knowledge Intelligence Platform for Explainable AI Decision Making

*"AXIOM doesn't just find information. It understands, reasons, and delivers trusted industrial decisions."*

</div>

---

# Problem Statement

Industrial enterprises generate massive amounts of knowledge across:

- OEM Manuals
- Standard Operating Procedures (SOPs)
- Maintenance Logs
- P&ID Drawings
- Inspection Reports
- Emails & Tickets
- Sensor Data
- Meeting Notes

However, this knowledge remains fragmented across multiple systems.

When engineers face a critical operational issue, valuable time is spent searching documents rather than solving problems.

Traditional RAG systems retrieve documents.

AXIOM reasons over industrial knowledge.

---

# What is AXIOM?

AXIOM is an **Industrial Knowledge Intelligence Platform** that transforms unstructured engineering knowledge into explainable operational decisions.

Instead of simply retrieving documents using semantic search, AXIOM builds a **Living Industrial Knowledge Graph**, performs **Hybrid Retrieval**, and reasons through an **Operational Reasoning Engine (ORE)** supported by multiple domain-specific AI agents.

The result is transparent, evidence-backed recommendations that engineers can trust.

---

# Key Features

- Multi-modal industrial document ingestion
- OCR & Layout-aware document understanding
- Living Industrial Knowledge Graph
- Hybrid Graph + Semantic Retrieval
- Operational Reasoning Engine (ORE)
- Multi-Agent Debate & Validation
- Contradiction Detection
- Engineering Rule Validation
- Explainable AI Recommendations
- Root Cause Analysis
- Knowledge Graph Visualization
- Timeline-based Asset History
- Confidence Scoring with Evidence
- Enterprise-ready Architecture

---

# Architecture

<div align="center">

<img src="assets/architecture.png" width="1100"/>

</div>

---

# System Workflow

```text
Industrial Documents
        │
        ▼
Document Intelligence
        │
        ▼
Knowledge Graph Construction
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
Explainable Decision Package
        │
        ▼
Mission Control Dashboard
```

---

# Architecture Overview

## 1. Multimodal Knowledge Ingestion

AXIOM accepts industrial knowledge from multiple sources:

- PDF Manuals
- P&ID Drawings
- SOPs
- Sensor Logs
- Emails
- Meeting Notes
- Maintenance Reports

---

## 2. Document Understanding

The ingestion pipeline extracts structured engineering knowledge using:

- OCR
- LayoutLM
- Entity Extraction
- Relationship Extraction
- Table Parsing
- Metadata Extraction

---

## 3. Living Industrial Knowledge Graph

Instead of isolated documents, AXIOM builds a continuously evolving industrial knowledge graph connecting:

- Equipment
- Components
- Engineers
- Failures
- SOPs
- Maintenance History

Knowledge is stored across:

- Neo4j
- pgvector
- TimescaleDB

---

## 4. Hybrid Retrieval Engine

Every user query is processed using:

- Graph Traversal
- Semantic Search
- Context Ranking
- Evidence Selection

This ensures only grounded knowledge reaches the reasoning layer.

---

## 5. Operational Reasoning Engine (ORE)

ORE is the intelligence core of AXIOM.

It performs:

- Evidence Collection
- Contradiction Detection
- Multi-Agent Debate
- Engineering Rule Validation
- Confidence Calculation
- Explainable Decision Generation

Unlike traditional RAG systems, reasoning is completely separated from retrieval.

---

## 6. Domain Agent Mesh

Specialized AI agents independently evaluate industrial evidence.

Current agents include:

- Safety Agent
- Reliability Agent
- Maintenance Agent
- Compliance Agent
- Production Agent
- Cost Agent

Conflicting opinions are explicitly modeled instead of averaged.

---

## 7. Explainable Decision Output

Every recommendation contains:

- Final Recommendation
- Confidence Score
- Supporting Evidence
- Source Citations
- Knowledge Graph View
- Root Cause Timeline

Engineers understand **why** the recommendation was generated.

---

## 8. Experience Layer

AXIOM supports multiple interfaces:

- Mission Control Dashboard
- Mobile Application
- Voice Interface
- AR Equipment Scanner
- Enterprise APIs
- Analytics Dashboard

---

# Why AXIOM?

Traditional Industrial AI

```text
Documents
      │
Vector Search
      │
LLM
      │
Answer
```

AXIOM

```text
Industrial Documents
        │
Knowledge Graph
        │
Hybrid Retrieval
        │
Operational Reasoning Engine
        │
Multi-Agent Validation
        │
Explainable Recommendation
```

AXIOM focuses on **trust**, **reasoning**, and **engineering evidence** rather than text generation.

---

# Technology Stack

| Layer | Technology |
|--------|------------|
| Frontend | React.js, Tailwind CSS |
| Backend | FastAPI |
| Programming Language | Python |
| OCR | Tesseract, LayoutLM |
| Knowledge Graph | Neo4j |
| Vector Store | pgvector |
| Time-series | TimescaleDB |
| Agent Framework | LangGraph |
| Database | PostgreSQL |
| LLM | OpenAI / Ollama |
| Visualization | React Flow |

---

# Future Scope

AXIOM is designed to integrate with:

- SAP PM
- IBM Maximo
- SCADA Systems
- OPC-UA
- Industrial IoT
- Digital Twins
- Predictive Maintenance Pipelines

---

# Project Highlights

- Explainable AI
- Industrial Knowledge Intelligence
- Multi-Agent Reasoning
- Hybrid Retrieval Architecture
- Knowledge Graph Intelligence
- Root Cause Analysis
- Enterprise-grade System Design

---

# Demo

📹 **Live Prototype Demonstration**

> *(Add your YouTube Unlisted link here)*

---

<div >

# AXIOM API

### Industrial Knowledge Intelligence Platform Backend

**The Unified Asset & Operations Brain**

REST API for Document Intelligence, Knowledge Graph Construction, Operational Reasoning, Root Cause Analysis and Explainable Industrial AI.

</div>

---

# Overview

AXIOM API is the backend service powering the **Industrial Knowledge Intelligence Platform**.

It provides APIs for:

- Document Ingestion
- Knowledge Graph Construction
- Hybrid Retrieval
- Operational Reasoning Engine (ORE)
- Multi-Agent Decision Making
- Root Cause Analysis
- Explainable AI Responses
- Telemetry & Timeline Services

The API is built using **FastAPI** and follows the **OpenAPI 3.1** specification.

---

# Architecture

```text
                Client Applications
                       │
     ┌─────────────────┼──────────────────┐
     │                 │                  │
 Dashboard         Mobile App      Voice Interface
     │                 │                  │
     └──────────── REST API ──────────────┘
                       │
      ┌────────────────┼────────────────┐
      │                │                │
 Document APIs   Reasoning APIs   Graph APIs
      │                │                │
      └──────────── AXIOM Core ─────────────┘
                       │
        Knowledge Graph + ORE + Agent Mesh
```

---

# Getting Started

Clone the repository

```bash
git clone https://github.com/yourusername/AXIOM.git

cd backend
```

Create virtual environment

```bash
python -m venv venv
```

Activate

Windows

```bash
venv\Scripts\activate
```

Linux / Mac

```bash
source venv/bin/activate
```

Install dependencies

```bash
pip install -r requirements.txt
```

Run

```bash
uvicorn app.main:app --reload
```

---

# API Documentation

Interactive Swagger UI

```
http://localhost:8000/docs
```

ReDoc

```
http://localhost:8000/redoc
```

OpenAPI JSON

```
http://localhost:8000/openapi.json
```

---

# API Modules

```
Document Intelligence
│
├── Document Upload
├── OCR
├── Entity Extraction
├── Relationship Extraction
└── Knowledge Graph Generation

Operational Reasoning Engine
│
├── Hybrid Retrieval
├── Evidence Collection
├── Multi-Agent Debate
├── Engineering Validation
└── Explainable Decision

Graph Services
│
├── Equipment
├── Timeline
├── Contradictions
└── Statistics

Root Cause Analysis

Telemetry
```

---

# API Endpoints

## Document APIs

### Ingest Industrial Document

```http
POST /api/v1/documents/ingest
```

Uploads industrial documents into AXIOM.

Supported files include

- PDF
- TXT
- Engineering Documents

Response

```json
{
  "document_id": "...",
  "status": "processing",
  "pipeline": [
    "OCR",
    "Entity Extraction",
    "Knowledge Graph",
    "Embedding"
  ]
}
```

---

### Get Ingestion Status

```http
GET /api/v1/documents/status/{doc_id}
```

Returns current processing stage.

---

# Operational Reasoning Engine

## Industrial Query

```http
POST /api/v1/reasoning/query
```

Example Request

```json
{
  "question":"Why did Pump P-2101 fail?"
}
```

Example Response

```json
{
  "recommendation":"Bearing degradation caused abnormal vibration.",
  "confidence":0.94,
  "citations":[...],
  "agent_opinions":[...]
}
```

---

# Root Cause Analysis

## Simulate RCA

```http
POST /api/v1/rca/simulate
```

Runs AI-assisted Root Cause Analysis.

Returns

- Root Cause
- Supporting Evidence
- Timeline
- Confidence
- Recommendation

---

# Knowledge Graph APIs

## Graph Statistics

```http
GET /api/v1/graph/stats
```

Returns

- Nodes
- Relationships
- Documents
- Knowledge Score

---

## Equipment List

```http
GET /api/v1/graph/equipment
```

Returns all equipment discovered from industrial documents.

---

## Equipment Details

```http
GET /api/v1/graph/equipment/{tag}
```

Returns

- Components
- Maintenance History
- Failures
- Related SOPs
- Timeline

---

## Knowledge Contradictions

```http
GET /api/v1/graph/contradictions
```

Lists conflicting engineering knowledge detected by ORE.

Examples

- Outdated SOP
- Conflicting OEM Manual
- Duplicate Maintenance Records

---

# Timeline API

## Equipment Timeline

```http
GET /api/v1/timeline/{tag}
```

Returns chronological history of

- Installation
- Maintenance
- Failures
- Repairs
- Inspections

---

# Telemetry API

## Latest Telemetry

```http
GET /api/v1/telemetry/latest
```

Returns

- Temperature
- Pressure
- RPM
- Vibration
- Flow Rate

---

# Health

```http
GET /health
```

Checks service availability.

Example

```json
{
    "status":"healthy"
}
```

---

# API Workflow

```text
Upload Document
        │
        ▼
OCR & Parsing
        │
        ▼
Knowledge Graph Construction
        │
        ▼
Hybrid Retrieval
        │
        ▼
Operational Reasoning Engine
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
Explainable Decision
        │
        ▼
REST Response
```

---

# Request Models

The API uses strongly typed Pydantic models.

## Models

- QueryRequest
- RCARequest
- UserContext
- BodyIngestDocument

---

# Response Models

- QueryResponse
- RCAResponse
- AgentOpinion
- DebateTurn
- EvidenceItem
- PipelineStep
- EnrichedIngestResponse

---

# Features

- FastAPI Backend
- OpenAPI 3.1
- Interactive Swagger Docs
- Knowledge Graph APIs
- Explainable AI
- Operational Reasoning Engine
- Multi-Agent Decision Support
- Root Cause Analysis
- Timeline Analytics
- Telemetry Services

---

# Tech Stack

| Component | Technology |
|------------|------------|
| Framework | FastAPI |
| Language | Python |
| API Spec | OpenAPI 3.1 |
| Validation | Pydantic |
| Knowledge Graph | Neo4j |
| Vector Database | pgvector |
| Time-series | TimescaleDB |
| AI Workflow | LangGraph |
| Database | PostgreSQL |

---

# Developed By

## Haasini Palagiri

**AI Engineer • Full Stack Developer • System Architect**

Designed and developed the complete backend architecture for AXIOM including:

- REST APIs
- Operational Reasoning Engine (ORE)
- Knowledge Graph APIs
- Document Intelligence Pipeline
- Explainable AI Services
- Root Cause Analysis Engine
- Multi-Agent Workflow
- FastAPI Backend

---

<div align="center">

### AXIOM API

**Retrieval and Reasoning as two distinct, auditable engineering disciplines.**

</div>

# Repository Structure

```text
AXIOM/
│
├── frontend/
├── backend/
├── graph/
├── agents/
├── api/
├── assets/
│     └── architecture.png
├── docs/
├── README.md
└── requirements.txt
```

---

# Developed By

## Haasini Palagiri

**Sole Developer | AI Engineer | Full Stack Developer**

Designed, Architected and Developed AXIOM as an end-to-end Industrial Knowledge Intelligence Platform.

Responsibilities included:

- System Architecture
- AI Workflow Design
- Operational Reasoning Engine (ORE)
- Knowledge Graph Design
- Frontend Development
- Backend Development
- API Integration
- Database Design
- Dashboard Design
- AI Agent Development

---

# Core Philosophy

> **Knowledge before Generation**

> **Evidence before Recommendation**

> **Reasoning before Decision**

> **Explainability before Automation**

> **Trust before Intelligence**

---
