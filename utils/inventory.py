"""Rebuild the artifact index explicitly after replacing a coherent notebook export."""
import json
from datetime import date

from config.contracts import BUNDLES, REGISTRY
from config.settings import MANIFEST, ROOT
from utils.loaders import digest, parse


def inventory():
    entries = {}
    for name, spec in REGISTRY.items():
        path = ROOT / spec.file
        entry = dict(file=spec.file, stage=spec.stage, key=spec.key, columns=spec.columns, status="missing")
        if path.exists():
            frame = parse(path, name)
            entry.update(status="verified", rows=len(frame), sha256=digest(path))
            for col in ("Date", "Tanggal", "Origin_Date", "Start_Date", "First_Origin", "Election_Date", "Target_Date", "Last_Target", "End_Date"):
                if col in frame:
                    entry.setdefault("coverage", {})[col] = [str(frame[col].min().date()), str(frame[col].max().date())]
        entries[name] = entry
    for name, filename in BUNDLES.items():
        path = ROOT / filename
        entry = dict(file=filename, status="missing", trusted_runtime={})
        if path.exists():
            entry.update(status="found", sha256=digest(path))
        entries[name] = entry
    return {"schema_version": 1, "provenance": "RupiahLens_FullDurasi.ipynb, S1–S10",
            "indexed": date.today().isoformat(), "artifacts": entries}


if __name__ == "__main__":
    data = inventory()
    temporary = MANIFEST.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(MANIFEST)
    print(f"{len(data['artifacts'])} artefak tercatat.")
