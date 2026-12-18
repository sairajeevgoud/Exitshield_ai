"""Run the controlled M07 evaluation harness and print measured metrics.

Usage (from C:\\ExitShieldAI):
    .\\.venv\\Scripts\\python.exe scripts\\run_m07_evaluation.py
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "backend"))

from app.core.config import Settings  # noqa: E402
from app.services.evaluation_service import run_controlled_evaluation  # noqa: E402


async def main() -> int:
    report = await run_controlled_evaluation(Settings())
    print(json.dumps(report.model_dump(mode="json"), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))

