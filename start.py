#!/usr/bin/env python3
"""
AXIOM — Startup Script
Validates all services, runs DB init, and launches the API server.
Run: python start.py
"""

import sys
import os
import subprocess
import time
import socket
import argparse

# Ensure UTF-8 output on Windows
if sys.platform == "win32":
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, Exception):
        pass

# Colour helpers
def green(s): return f"\033[92m{s}\033[0m"
def red(s):   return f"\033[91m{s}\033[0m"
def yellow(s): return f"\033[93m{s}\033[0m"
def bold(s):  return f"\033[1m{s}\033[0m"
def cyan(s):  return f"\033[96m{s}\033[0m"

BANNER = cyan("""
+==================================================================+
|          AXIOM -- The Unified Asset & Operations Brain           |
|          Industrial Knowledge Intelligence Platform              |
+==================================================================+
""")


def wait_for_port(host: str, port: int, timeout: int = 30) -> bool:
    """Wait until a TCP port is available."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with socket.create_connection((host, port), timeout=1):
                return True
        except (ConnectionRefusedError, OSError):
            time.sleep(1)
    return False


def check_docker() -> bool:
    """Check Docker is running."""
    try:
        result = subprocess.run(
            ["docker", "info"], capture_output=True, timeout=5
        )
        return result.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


def start_docker_services():
    """Start Neo4j and TimescaleDB via Docker Compose."""
    print(f"\n{bold('Starting Docker services...')}")
    result = subprocess.run(
        ["docker", "compose", "up", "-d"],
        capture_output=False,
    )
    if result.returncode != 0:
        print(red("  Docker Compose failed. Check docker-compose.yml."))
        return False
    print(green("  Docker Compose started"))
    return True


def wait_for_databases():
    """Wait for Neo4j (7687) and PostgreSQL (5433) to be ready."""
    print(f"\n{bold('Waiting for databases...')}")

    print("  Neo4j on bolt://localhost:7687 ...", end=" ", flush=True)
    if wait_for_port("localhost", 7687, timeout=60):
        print(green("READY"))
    else:
        print(yellow("TIMEOUT (Neo4j may need more time — continuing)"))

    print("  PostgreSQL on localhost:5433 ...", end=" ", flush=True)
    if wait_for_port("localhost", 5433, timeout=60):
        print(green("READY"))
    else:
        print(yellow("TIMEOUT (PostgreSQL may need more time — continuing)"))

    # Extra wait for Neo4j bolt protocol readiness
    time.sleep(5)


def run_seed():
    """Run the knowledge graph seed script."""
    print(f"\n{bold('Seeding knowledge graph...')}")
    result = subprocess.run(
        [sys.executable, "-m", "db_init.seed.seed_graph"],
        capture_output=False,
    )
    if result.returncode == 0:
        print(green("  Knowledge graph seeded successfully"))
    else:
        print(yellow("  Seed had issues (DB may already be populated, or not ready yet)"))


def check_python_deps():
    """Verify critical Python packages are installed."""
    print(f"\n{bold('Checking Python dependencies...')}")
    required = [
        ("fastapi", "fastapi"),
        ("uvicorn", "uvicorn"),
        ("neo4j", "neo4j"),
        ("psycopg2", "psycopg2"),
        ("pydantic", "pydantic"),
        ("rapidfuzz", "rapidfuzz"),
        ("fitz", "PyMuPDF"),
        ("cv2", "opencv-python"),
    ]
    all_ok = True
    for import_name, package_name in required:
        try:
            __import__(import_name)
            print(f"  {green('✓')} {package_name}")
        except ImportError:
            print(f"  {red('✗')} {package_name} — run: pip install {package_name}")
            all_ok = False

    return all_ok


def launch_server(host: str = "0.0.0.0", port: int = 8000, reload: bool = False):
    """Launch the FastAPI server with uvicorn."""
    print(f"\n{bold('Launching AXIOM server...')}")
    print(f"  Dashboard: {cyan(f'http://localhost:{port}')}")
    print(f"  API Docs:  {cyan(f'http://localhost:{port}/docs')}")
    print(f"  Health:    {cyan(f'http://localhost:{port}/health')}")
    print()

    cmd = [
        sys.executable, "-m", "uvicorn",
        "backend.main:app",
        "--host", host,
        "--port", str(port),
    ]
    if reload:
        cmd.append("--reload")

    subprocess.run(cmd)


def main():
    parser = argparse.ArgumentParser(description="AXIOM Startup Script")
    parser.add_argument("--no-docker", action="store_true", help="Skip Docker Compose startup")
    parser.add_argument("--no-seed", action="store_true", help="Skip knowledge graph seeding")
    parser.add_argument("--no-deps-check", action="store_true", help="Skip dependency verification")
    parser.add_argument("--host", default="0.0.0.0", help="Server host")
    parser.add_argument("--port", type=int, default=8000, help="Server port")
    parser.add_argument("--reload", action="store_true", help="Enable hot reload (dev mode)")
    args = parser.parse_args()

    print(BANNER)

    # Step 1: Check Python deps
    if not args.no_deps_check:
        deps_ok = check_python_deps()
        if not deps_ok:
            print(red("\nMissing dependencies. Install with: pip install -r requirements.txt"))
            sys.exit(1)

    # Step 2: Start Docker
    if not args.no_docker:
        if not check_docker():
            print(red("\nDocker is not running. Start Docker Desktop and retry."))
            print(yellow("Or run with --no-docker to skip Docker startup."))
            sys.exit(1)

        if not start_docker_services():
            sys.exit(1)

        wait_for_databases()

    # Step 3: Seed DB
    if not args.no_seed:
        run_seed()

    # Step 4: Launch server
    launch_server(args.host, args.port, args.reload)


if __name__ == "__main__":
    main()
