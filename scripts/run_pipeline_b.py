"""Pipeline B: contract rendered to page images -> multimodal LLM -> same schema, grounding and prompt as A.

  uv run python scripts/run_pipeline_b.py --split dev --only-shorter 20000 --limit 3 --prompt a_v3 --run b_dev_smoke

Takes the same arguments as run_pipeline_a.py (images are always on).
"""
import runpy
import sys
from pathlib import Path

sys.argv.append("--images")
runpy.run_path(str(Path(__file__).with_name("run_pipeline_a.py")), run_name="__main__")
