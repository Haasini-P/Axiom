"""
AXIOM — FastAPI Application Entry Point
The Unified Asset & Operations Brain
"""

import sys
import os
import logging

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Ensure UTF-8 output on Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, Exception):
        pass

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
from dotenv import load_dotenv

# Load environment
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env"))

from backend.config import settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("axiom")

# Global service instances
_neo4j_driver = None
_vector_store = None
_ingestion_worker = None
_ore_engine = None
_telemetry = None


def get_neo4j_driver():
    return _neo4j_driver

def get_vector_store():
    return _vector_store

def get_ingestion_worker():
    return _ingestion_worker

def get_ore_engine():
    return _ore_engine

def get_telemetry():
    return _telemetry


class MockVectorStore:
    """Minimal in-memory vector store mock for when PostgreSQL is unavailable."""
    def close(self): pass
    def store_chunk(self, *a, **kw): pass
    def store_chunks_batch(self, *a, **kw): pass
    def similarity_search(self, *a, **kw): return []
    def get_chunks_by_doc(self, *a, **kw): return []
    def get_ingestion_status(self, *a, **kw): return None
    def log_ingestion(self, *a, **kw): pass
    def update_ingestion_status(self, *a, **kw): pass
    def log_audit(self, *a, **kw): pass
    def generate_simple_embedding(self, text: str):
        import hashlib, struct
        embedding = []
        text_lower = text.lower().strip()
        for i in range(384):
            chunk = f"{text_lower}_{i}"
            h = hashlib.md5(chunk.encode()).digest()
            val = struct.unpack('f', h[:4])[0]
            val = (val % 2.0) - 1.0
            embedding.append(round(val, 6))
        return embedding


def _create_mock_vector_store():
    return MockVectorStore()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown lifecycle."""
    global _neo4j_driver, _vector_store, _ingestion_worker, _ore_engine, _telemetry

    logger.info("=" * 60)
    logger.info("  AXIOM — The Unified Asset & Operations Brain")
    logger.info("  Starting services...")
    logger.info("=" * 60)

    # Initialize Neo4j (fall back to in-memory mock if unavailable)
    try:
        from backend.retrieval.neo4j_driver import Neo4jDriver
        _neo4j_driver = Neo4jDriver(
            settings.neo4j_uri, settings.neo4j_user, settings.neo4j_password
        )
        if _neo4j_driver.verify_connectivity():
            logger.info("✅ Neo4j connected")
        else:
            raise ConnectionError("Neo4j not reachable")
    except Exception as e:
        logger.warning(f"⚠️ Neo4j unavailable ({e}) — using in-memory mock graph")
        from backend.retrieval.mock_graph import MockNeo4jDriver
        _neo4j_driver = MockNeo4jDriver()
        logger.info("✅ Mock Neo4j driver loaded with demo data")

    # Initialize PostgreSQL/pgvector (fall back to mock if unavailable)
    try:
        from backend.retrieval.vector_store import VectorStore
        vs = VectorStore(settings.postgres_dsn)
        # Test the connection by actually connecting
        vs._get_conn()
        _vector_store = vs
        logger.info("✅ PostgreSQL/pgvector connected")
    except Exception as e:
        logger.warning(f"⚠️ PostgreSQL unavailable ({e}) — using mock vector store")
        _vector_store = _create_mock_vector_store()

    # Initialize Ingestion Worker
    if _neo4j_driver and _vector_store:
        try:
            from backend.ingestion.ingestion_worker import IngestionWorker
            _ingestion_worker = IngestionWorker(_neo4j_driver, _vector_store)
            logger.info("✅ Ingestion worker ready")
        except Exception as e:
            logger.warning(f"⚠️ Ingestion worker init failed: {e}")

    # Initialize ORE
    try:
        from backend.reasoning.ore_engine import OREEngine
        _ore_engine = OREEngine()
        logger.info("✅ Operational Reasoning Engine ready")
    except Exception as e:
        logger.warning(f"⚠️ ORE init failed: {e}")

    # Initialize Telemetry Simulator
    if settings.telemetry_enabled:
        try:
            from backend.simulators.telemetry_generator import TelemetryGenerator
            _telemetry = TelemetryGenerator(settings.postgres_dsn, settings.telemetry_interval_sec)
            _telemetry.start()
            logger.info("✅ Telemetry simulator running")
        except Exception as e:
            logger.warning(f"⚠️ Telemetry simulator failed: {e}")

    logger.info("=" * 60)
    logger.info("  AXIOM ready. Dashboard: http://localhost:8000")
    logger.info("  API docs: http://localhost:8000/docs")
    logger.info("=" * 60)

    yield

    # Shutdown
    logger.info("Shutting down AXIOM...")
    if _telemetry:
        _telemetry.stop()
    if _neo4j_driver:
        _neo4j_driver.close()
    if _vector_store:
        _vector_store.close()


# Create FastAPI app
app = FastAPI(
    title="AXIOM — The Unified Asset & Operations Brain",
    description=(
        "Industrial Knowledge Intelligence Platform. "
        "Retrieval + Reasoning as two distinct, auditable engineering disciplines."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount frontend static files
frontend_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
if os.path.isdir(frontend_dir):
    app.mount("/static", StaticFiles(directory=frontend_dir), name="static")

# Include routers
from backend.routers.documents import router as documents_router
from backend.routers.reasoning import router as reasoning_router
from backend.routers.rca import router as rca_router
from backend.routers.graph import router as graph_router

app.include_router(documents_router)
app.include_router(reasoning_router)
app.include_router(rca_router)
app.include_router(graph_router)


@app.get("/")
async def root():
    """Serve the frontend dashboard."""
    index_path = os.path.join(frontend_dir, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {
        "name": "AXIOM — The Unified Asset & Operations Brain",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    services = {
        "neo4j": _neo4j_driver is not None,
        "postgres": _vector_store is not None,
        "ingestion": _ingestion_worker is not None,
        "ore": _ore_engine is not None,
        "telemetry": _telemetry is not None,
    }
    all_healthy = all(services.values())
    return {
        "status": "healthy" if all_healthy else "degraded",
        "services": services,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.main:app",
        host=settings.backend_host,
        port=settings.backend_port,
        reload=True,
    )
