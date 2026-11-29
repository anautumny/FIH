"""Validate the original library without importing or launching preview scripts.

Run: python tools/audit_project.py [--decode] [--output path.json]
Only --decode requires Pygame; all reference and database checks use stdlib.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]


def audit(root=ROOT, decode=False):
    root = Path(root)
    errors, warnings = [], []
    references = set()
    documents = {}
    sources = sorted(root.glob("*.json")) + sorted((root / "data").glob("*.json"))
    for path in sources:
        try:
            documents[path.relative_to(root).as_posix()] = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, OSError) as exc:
            errors.append(f"{path.name}: {exc}")

    def check_reference(value, source):
        if not value.startswith(("assets/", "data/", "previews/")):
            return
        references.add(value)
        if not (root / value).exists():
            errors.append(f"{source}: missing {value}")

    def walk(value, source):
        if isinstance(value, dict):
            for key, child in value.items():
                check_reference(key, source)
                walk(child, source)
        elif isinstance(value, list):
            for child in value:
                walk(child, source)
        elif isinstance(value, str):
            check_reference(value, source)

    for source, document in documents.items():
        walk(document, source)

    sizes = {}
    pngs = sorted((root / "assets").rglob("*.png"))
    previews = sorted((root / "previews").rglob("*.png"))
    for path in pngs + previews:
        try:
            with path.open("rb") as stream:
                header = stream.read(24)
            if header[:8] != b"\x89PNG\r\n\x1a\n":
                raise ValueError("invalid PNG header")
            sizes[path.relative_to(root).as_posix()] = list(struct.unpack(">II", header[16:24]))
        except (ValueError, OSError, struct.error) as exc:
            errors.append(f"{path.name}: {exc}")

    # Manifests use both path-keyed dictionaries and path/size record lists.
    def dimensions(value, source):
        if isinstance(value, dict):
            for key, child in value.items():
                if key in sizes and isinstance(child, dict):
                    expected = child.get("size")
                    if expected is None and "width" in child and "height" in child:
                        expected = [child["width"], child["height"]]
                    if expected and expected != sizes[key]:
                        warnings.append(f"{source}: {key} declares {expected}, actual {sizes[key]}")
                dimensions(child, source)
            path = value.get("path")
            if path in sizes and value.get("size") and value["size"] != sizes[path]:
                warnings.append(f"{source}: {path} declares {value['size']}, actual {sizes[path]}")
        elif isinstance(value, list):
            for child in value:
                dimensions(child, source)

    for source, document in documents.items():
        dimensions(document, source)

    fish = documents.get("data/fish.json", [])
    rods = documents.get("data/rods.json", [])
    baits = documents.get("data/baits.json", [])
    bosses = documents.get("data/bosses.json", [])
    levels = documents.get("data/levels.json", [])
    for name, records, expected in (("fish", fish, 63), ("rods", rods, 16),
                                     ("baits", baits, 14), ("bosses", bosses, 6),
                                     ("levels", levels, 6)):
        ids = [record["id"] for record in records]
        if len(records) != expected or len(set(ids)) != len(ids):
            errors.append(f"{name}: expected {expected} unique records, got {len(records)}")
    rod_by_id = {r["id"]: r for r in rods}
    bait_ids = {b["id"] for b in baits}
    boss_by_id = {b["id"]: b for b in bosses}
    global_catches=[f for f in fish if f.get('global_catch')]
    if len(global_catches)!=2 or {f['kind'] for f in global_catches}!={'secret','trash'}:
        errors.append('Expected one global secret and one global trash catch')
    for f in global_catches:
        if (f['level_id']!='global' or f['spot_id']!='any' or f['rarity']!=f['kind']
                or f['fixed_bite_chance']!={'secret':.0012,'trash':.005}.get(f['kind'])
                or any(f.get(key)!='any' for key in ('preferred_bait','preferred_season','preferred_time','preferred_weather'))
                or f['weight_min_kg']>f['weight_max_kg'] or not f['discovery_hint'].strip()):
            errors.append(f"{f['id']}: invalid global novelty profile")
    if documents.get('data/global_catches.json')!=global_catches:
        errors.append('Global catch source profiles differ from the production catalog')
    for level in levels:
        map_data = documents.get(level["map"], {})
        zones = {zone["id"]: zone for zone in map_data.get("fishing_zones", [])}
        local_fish = [f for f in fish if f["level_id"] == level["id"]]
        if len(local_fish) != (1 if level["id"] == "final_boss" else 9+levels.index(level)+1):
            errors.append(f"{level['id']}: incorrect index size")
        for tile in map_data.get("tiles", []):
            base = tile["asset"]
            # demo_map uses paths relative to shared; production maps use root paths.
            for index in range(3) if tile.get("animated") else (None,):
                check_reference(base + (f"/{index:02}.png" if index is not None else ""), level["map"])
        for f in local_fish:
            penalty = f.get('progress_speed_penalty_pct')
            if type(penalty) is not int or not 0 <= penalty <= 90:
                errors.append(f"{f['id']}: invalid progress-speed penalty")
            if f["spot_id"] not in zones:
                errors.append(f"{f['id']}: unknown fishing zone {f['spot_id']}")
            if f["weight_min_kg"] > f["weight_max_kg"]:
                errors.append(f"{f['id']}: reversed weight bounds")
            secret=f['kind']=='secret'
            if f["preferred_bait"] and f["preferred_bait"] not in bait_ids and not (secret and f['preferred_bait']=='any'):
                errors.append(f"{f['id']}: unknown bait")
            if secret and (any(f.get(key)!='any' for key in ('preferred_bait','preferred_season','preferred_time','preferred_weather'))
                    or f.get('fixed_bite_chance')!=.0012):
                errors.append(f"{f['id']}: secret must have fixed odds and Any preferences")
            if ((not secret and (f.get('preferred_season') not in ('spring', 'summer', 'autumn', 'winter')
                    or f.get('preferred_time') not in ('day', 'night')
                    or f.get('preferred_weather') not in ('clear', 'cloudy', 'drizzle', 'storm', 'thunder', 'fog')))
                    or not f.get('discovery_hint', '').strip()):
                errors.append(f"{f['id']}: invalid preferences or missing discovery clue")
            if f["kind"] in ("regional_boss","final_boss"):
                rod = rod_by_id.get(f["required_rod_id"])
                if rod is None or rod["max_kg"] < f["weight_max_kg"]:
                    errors.append(f"{f['id']}: impossible required rod capacity")
                boss = boss_by_id.get(f["id"], {})
                if boss.get('progress_speed_penalty_pct') != penalty:
                    errors.append(f"{f['id']}: conflicting boss progress-speed penalty")
                if boss.get("required_rod_id") != f["required_rod_id"]:
                    errors.append(f"{f['id']}: conflicting boss rod requirements")
        for npc in map_data.get("npcs", []):
            if npc["y"] != map_data.get("ground_y"):
                warnings.append(f"{level['map']}: {npc['id']} feet y={npc['y']}, player ground={map_data['ground_y']}; preserve stall anchoring")

    # The earliest sample map resolves assets from the shared environment directory.
    demo = documents.get("demo_map.json", {})
    for entry in demo.get("tiles", []) + demo.get("props", []):
        base = "assets/environments/shared/" + entry["asset"]
        for frame in range(3) if entry.get("animated") else (None,):
            check_reference(base + (f"/{frame:02}.png" if frame is not None else ""), "demo_map.json")

    audio = sorted((root / "assets/audio").rglob("*.ogg")) + sorted((root / "assets/audio").rglob("*.wav"))
    decoded = {"images": 0, "audio": 0}
    if decode:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
        os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
        import pygame
        pygame.init()
        try:
            for path in pngs + previews:
                try:
                    pygame.image.load(str(path))
                    decoded["images"] += 1
                except pygame.error as exc:
                    errors.append(f"Decode {path.name}: {exc}")
            for path in audio:
                try:
                    pygame.mixer.Sound(str(path))
                    decoded["audio"] += 1
                except pygame.error as exc:
                    errors.append(f"Decode {path.name}: {exc}")
        finally:
            pygame.quit()
    return {
        "counts": {"asset_pngs": len(pngs), "preview_pngs": len(previews),
                   "audio_files": len(audio), "json_files": len(documents),
                   "references": len(references), "fish": len(fish), "rods": len(rods),
                   "baits": len(baits), "bosses": len(bosses),
                   "fish_by_region": dict(Counter(f["level_id"] for f in fish))},
        "decoded": decoded, "errors": sorted(set(errors)), "warnings": sorted(set(warnings)),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--decode", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = audit(decode=args.decode)
    formatted = json.dumps(report, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(formatted + "\n", encoding="utf-8")
    print(formatted)
    return bool(report["errors"])


if __name__ == "__main__":
    sys.exit(main())
