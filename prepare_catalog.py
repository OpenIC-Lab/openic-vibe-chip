"""Prepare the seven display sections offline and print the server's snapshot ID."""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

import import_analog
import import_rtllm


ROOT = Path(__file__).resolve().parent / "catalog"
DISPLAY = ROOT / "public"
# Order is part of the snapshot format in openic-server/internal/vibecatalog.
SECTIONS = ("digital", "analog", "champions", "podium", "awards", "limits", "research")


def distinct(entries):
    row = dict(entries)
    if len(row) != len(entries):
        raise ValueError("duplicate field in display data")
    return row


def reject_number(value):
    raise ValueError(f"invalid JSON number {value}")


def parse(raw):
    return json.loads(raw.decode("utf-8"), object_pairs_hook=distinct, parse_constant=reject_number)


def encode(data):
    return (json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode()


def check_ids(section, rows, key="id"):
    identifiers = [row[key] for row in rows]
    if (not identifiers or len(set(identifiers)) != len(identifiers)
            or not all(isinstance(v, str) and v.strip() for v in identifiers)):
        raise ValueError(f"{section}: empty or duplicate identifiers")


def prepare(rtllm):
    # The other five sections are curated directly, without a second source copy.
    inputs = {name: (DISPLAY / (name + ".json")).read_bytes() for name in SECTIONS
              if name != "analog" and not (name == "digital" and rtllm)}
    analog = parse((ROOT / "sources/analog.json").read_bytes())
    inputs["analog"] = encode(import_analog.build(analog))
    if rtllm:
        with import_rtllm.upstream(rtllm) as (names, read):
            inputs["digital"] = encode(import_rtllm.build(names, read))
    if any(len(data) > 2 * 1024 * 1024 for data in inputs.values()):
        raise ValueError("section exceeds the server's 2 MiB limit")

    catalog = {key: parse(raw) for key, raw in inputs.items()}
    for name in ("analog", "digital"):
        check_ids(name, catalog[name]["tasks"])
    check_ids("awards", catalog["awards"]["items"])
    check_ids("champions", catalog["champions"])
    podium = catalog["podium"]
    check_ids("podium", podium["finalists"])
    check_ids("podium", podium["fields"], "key")
    reserved = {podium["id"] + suffix for suffix in ("", "-silver", "-bronze")}
    if reserved.intersection(item["id"] for item in catalog["champions"]):
        raise ValueError("podium links overlap with a champion ID")
    if set(catalog["research"]) != {"ai-for-chip", "chip-for-ai"}:
        raise ValueError("research directions do not match the journal")
    limits = catalog["limits"]
    check_ids("limits", limits["processes"], "pdk")
    check_ids("limits", limits["questions"], "question")
    pdks = {p["pdk"] for p in limits["processes"]}
    for item in limits["questions"]:
        if set(item["cases"]) != pdks:
            raise ValueError(f"incomplete process matrix for {item['question']}")
    return inputs


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--rtllm-zip", type=Path, help="also rebuild digital practice from a pinned upstream ZIP")
    args = cli.parse_args()
    if args.rtllm_zip and not args.rtllm_zip.is_file():
        cli.error("provide the RTLLM revision ZIP file")
    inputs = prepare(args.rtllm_zip)
    digest = hashlib.sha256()
    for name in SECTIONS:
        raw = inputs[name]
        path = DISPLAY / (name + ".json")
        if not path.exists() or path.read_bytes() != raw:
            with NamedTemporaryFile(dir=DISPLAY, delete=False) as tmp:
                tmp.write(raw)
            Path(tmp.name).replace(path)
        digest.update(f"{name}:{len(raw)}:".encode())
        digest.update(raw)
        print(f"{path.name}  {len(raw)} bytes")
    print("revision", digest.hexdigest())


if __name__ == "__main__":
    main()
