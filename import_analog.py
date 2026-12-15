"""Compile reviewed practice metadata into the public analog task catalog.

Edit catalog/sources/analog.json, then run python3 import_analog.py. A layout
references a design with "pair" or declares a separately licensed "origin".
No solution, benchmark netlist, PDK, or private test data enters the output.
"""
import json
from pathlib import Path
import re

CATALOG = Path(__file__).resolve().parent / "catalog"
SOURCES = {
    "design": {
        "source": "Analog Design Bench",
        "repo": "https://github.com/Arcadia-1/analog-design-bench",
        "ref": "972f7cd7c95381134387b250edf18f3bd23bdd25",
    },
    "layout": {
        "source": "AnalogLayoutWorld",
        "repo": "https://github.com/Nova-Silicon/AnalogLayoutWorld",
        "ref": "312c3a02635de9b8c74eac00f784a164c1ddbe0b",
    },
}
LAYOUT_CREDITS = {
    "NovaSilicon": ("Apache-2.0", []),
    "AJC": ("Apache-2.0", ["ajcci"]),
    "LOADBench": ("CC-BY-4.0", [
        "Markus Leibl", "Filipe Azevedo", "Stefan Uhlich", "Andrea Bonetti",
        "Arun Venkitaraman", "Chia-Yu Hsieh", "Phuoc Pham", "Lorenzo Servadei",
        "Helmut Graeb", "Ricardo Martins",
    ]),
}
PUBLIC = {"id", "zh", "en", "aimZh", "aimEn"}


def build(library):
    if set(library) != set(SOURCES):
        raise ValueError("expected design and layout arrays")
    tasks = {}
    for kind, metadata in SOURCES.items():
        rows = library[kind]
        if not isinstance(rows, list) or not rows:
            raise ValueError(f"empty {kind} library")
        for row in rows:
            key = row["id"]
            extra = "authors" if kind == "design" else "pair" if "pair" in row else "origin"
            if set(row) != PUBLIC | {extra} or not all(
                isinstance(row[f], str) and row[f].strip() for f in PUBLIC
            ):
                raise ValueError(f"unexpected or missing public fields in {key}")
            if key in tasks or not re.fullmatch(r"[a-z0-9][a-z0-9-]*", key):
                raise ValueError(f"invalid or duplicate task ID {key}")
            task = dict(row, kind=kind, **metadata)
            if kind == "design":
                authors = row["authors"]
                if not isinstance(authors, list) or not authors or not all(
                    isinstance(name, str) and name.strip() for name in authors
                ):
                    raise ValueError(f"missing author credits for {key}")
                task.update(origin=metadata["source"], license="CC-BY-NC-4.0")
            else:
                if "pair" in row:
                    design = tasks.get(row["pair"])
                    if not design or design["kind"] != "design" or "pair" in design:
                        raise ValueError(f"expected one unpaired design for {key}")
                    design["pair"] = key
                    task["origin"] = design["source"]
                    license_id, authors = design["license"], design["authors"]
                else:
                    if row["origin"] not in LAYOUT_CREDITS:
                        raise ValueError(f"unreviewed layout origin for {key}")
                    license_id, authors = LAYOUT_CREDITS[row["origin"]]
                task.update(license=license_id, authors=["NovaSilicon Team", *authors])
            tasks[key] = task
    return {"tasks": list(tasks.values())}


if __name__ == "__main__":
    source = CATALOG / "sources/analog.json"
    output = CATALOG / "public/analog.json"
    compiled = build(json.loads(source.read_text(encoding="utf-8")))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(compiled, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
