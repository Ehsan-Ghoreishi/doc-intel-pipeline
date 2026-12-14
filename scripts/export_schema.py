"""Write the JSON Schema of ContractExtraction (used for structured-output prompts)."""
import json
import sys
from pathlib import Path

from docintel.schema import ContractExtraction

out = Path(sys.argv[1] if len(sys.argv) > 1 else "schema.json")
out.write_text(json.dumps(ContractExtraction.model_json_schema(), indent=2))
print("wrote", out)
