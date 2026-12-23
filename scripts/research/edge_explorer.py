"""Make an offline, read-only budget explorer for a completed engineering check."""

import argparse
import json
from pathlib import Path


def render(folder):
    audit = json.loads((folder / "audit.json").read_text(encoding="utf8"))
    facts = json.loads((folder / "boundaries.json").read_text(encoding="utf8"))
    baseline = audit["comparisons"][1]["cases"]
    data = dict(curve=facts["curve"], cases={k: {m: [r["calls"], r["body_bytes"], r["status"]]
                for m, r in row.items()} for k, row in baseline.items()})
    template = Path(__file__).with_name("edge_explorer.html").read_text(encoding="utf8")
    with (folder / "explorer.html").open("x", encoding="utf8") as output:
        output.write(template.replace("/*INPUT*/null", json.dumps(data).replace("<", "\\u003c")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    render(parser.parse_args().folder)
