"""Standalone cross-process live Hindsight verification runner for M01-E & M01-F.

Usage (from C:\\ExitShieldAI):
    .\\.venv\\Scripts\\python.exe scripts\\verify_m01_live_memory.py
"""

from __future__ import annotations

import asyncio
import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = REPO_ROOT / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import Settings  # noqa: E402
from app.memory.adapter import HindsightMemoryAdapter  # noqa: E402


async def check_readiness() -> int:
    settings = Settings()
    adapter = HindsightMemoryAdapter(settings)
    try:
        status = await adapter.check_status(request_id="cli-m01-status")
        print("=== M01 Hindsight Connectivity Status ===")
        print(json.dumps(status.model_dump(), indent=2))
        if not status.configured:
            print(
                "\n[BLOCKED] Live Hindsight API key is not configured in C:\\ExitShieldAI\\.env.\n"
                "Set HINDSIGHT_API_KEY=<your_real_key> in C:\\ExitShieldAI\\.env and rerun this script."
            )
            return 2
        if not status.reachable or not status.bank_verified:
            print(f"\n[BLOCKED] Hindsight bank verification failed: {status.message}")
            return 1
    finally:
        await adapter.aclose()

    print("\n=== Executing Live Pytest Integration & Cross-Process Persistence Check ===")
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "tests/test_memory_live.py", "-v", "-rs"],
        cwd=str(BACKEND_DIR),
        check=False,
    )
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(asyncio.run(check_readiness()))

