"""Turn CUADv1.json into per-contract text files, CUAD span labels for our fields, and a fixed split.

Usage: python scripts/prepare_data.py PATH/TO/CUADv1.json
Writes: data/contracts/<id>.txt, data/spans/<id>.json, data/split.json
"""
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from docintel.fields import FIELDS  # noqa: E402

SEED, N_DEV, N_TEST = 42, 30, 40
ROOT = Path(__file__).resolve().parents[1] / "data"


def main(src: str) -> None:
    docs = json.load(open(src))["data"]
    (ROOT / "contracts").mkdir(parents=True, exist_ok=True)
    (ROOT / "spans").mkdir(parents=True, exist_ok=True)
    ids = []
    for doc in docs:
        cid = doc["title"]
        para = doc["paragraphs"][0]
        (ROOT / "contracts" / f"{cid}.txt").write_text(para["context"])
        spans = {key: [] for key in FIELDS.values()}
        for qa in para["qas"]:
            cat = qa["id"].split("__")[-1]
            if cat in FIELDS:
                spans[FIELDS[cat]] = [a["text"] for a in qa["answers"]]
        (ROOT / "spans" / f"{cid}.json").write_text(json.dumps(spans, indent=1))
        ids.append(cid)
    ids.sort()
    random.Random(SEED).shuffle(ids)
    split = {
        "dev": ids[:N_DEV],
        "test": ids[N_DEV : N_DEV + N_TEST],
        "pool": ids[N_DEV + N_TEST :],
    }
    (ROOT / "split.json").write_text(json.dumps(split, indent=1))
    print({k: len(v) for k, v in split.items()})


if __name__ == "__main__":
    main(sys.argv[1])
