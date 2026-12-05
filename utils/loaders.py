import hashlib
import json
from pathlib import Path
from zipfile import BadZipFile

import numpy as np
import pandas as pd
import streamlit as st

from config.contracts import REGISTRY
from config.settings import MANIFEST, ROOT, MAIN_START


class ArtifactError(ValueError):
    """Actionable, user-visible problem with the local export."""


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def manifest():
    try:
        return json.loads(MANIFEST.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ArtifactError("Pulihkan config/artifact_manifest.json dari paket ekspor.") from exc


TEXT = set("President_Era Government_Term Model Scenario Target_Mode Dataset Feature Group Order Status Best_Params params Direction Kurs".split())
DATE = set("Date Target_Date Tanggal Start_Date End_Date Election_Date Inauguration_Date First_Origin Last_Origin Last_Target Origin_Date Fit_Cutoff".split())


def parse(path, name):
    spec = REGISTRY[name]
    df = pd.read_excel(path) if path.suffix == ".xlsx" else pd.read_csv(path)
    missing = set(spec.columns).difference(df)
    if missing or df.empty:
        raise ArtifactError(f"{path.name} kosong atau kolom kurang {sorted(missing)}.")
    for col in spec.columns:
        values = df[col]
        if col == "Champion":
            df[col] = values.astype(str).map({"True": True, "False": False, "true": True, "false": False})
        elif col in DATE or col.startswith("Target_Date_"):
            fmt = "%m/%d/%Y %I:%M:%S %p" if col == "Tanggal" else "%Y-%m-%d"
            df[col] = pd.to_datetime(values, format=fmt, errors="raise")
        elif col not in TEXT:
            df[col] = pd.to_numeric(values, errors="raise")
            if np.isinf(df[col]).any():
                raise ArtifactError(f"{path.name} memuat nilai tak hingga pada {col}.")
        nullable = (name == "features" and col.startswith("Target_")) or (
            name == "clean" and col in ("President_Era", "Government_Term"))
        if not nullable and df[col].isna().any():
            raise ArtifactError(f"Nilai kosong atau tidak valid pada {path.name}, kolom {col}.")
    if df.duplicated(list(spec.key)).any() or df[list(spec.key)].isna().any().any():
        raise ArtifactError(f"Kunci duplikat atau kosong pada {path.name} ({', '.join(spec.key)}).")
    if name == "clean" and df.loc[df.Date >= MAIN_START, ["President_Era", "Government_Term"]].isna().any().any():
        raise ArtifactError(f"Label pemerintahan kosong dalam periode utama {path.name}.")
    if "JISDOR" in df and (df.JISDOR <= 0).any():
        raise ArtifactError(f"Kurs harus positif pada {path.name}.")
    if "Date" in df:
        df = df.sort_values("Date", kind="stable").reset_index(drop=True)
    if name == "features":
        for h in (1, 5, 20):
            target = df.JISDOR.shift(-h)
            if (not df[f"Target_Date_{h}"].equals(df.Date.shift(-h)) or
                    not np.allclose(df[f"Target_{h}"], target, equal_nan=True) or
                    not np.allclose(df[f"Target_Return_{h}"], target / df.JISDOR - 1, equal_nan=True)):
                raise ArtifactError(f"{path.name} memiliki label H{h} yang tidak sejajar dengan publikasi.")
    if name == "pred" and (not df.Target_Date.gt(df.Date).all() or
            not np.allclose(df.Residual, df.Actual-df.Predicted, atol=1e-9)):
        raise ArtifactError(f"Target atau residual tidak konsisten pada {path.name}.")
    return df


@st.cache_data(show_spinner=False, max_entries=64)
def _read(name, filename, stamp, size, checksum):
    path = Path(filename)
    if digest(path) != checksum:
        raise ArtifactError(f"Checksum {path.name} berbeda dari manifest. Periksa versi paket ekspor.")
    return parse(path, name)


def load(name):
    spec = REGISTRY[name]
    path = ROOT / spec.file
    try:
        stat = path.stat()
        entry = manifest()["artifacts"][name]
        return _read(name, str(path), stat.st_mtime_ns, stat.st_size, entry["sha256"])
    except ArtifactError:
        raise
    except FileNotFoundError as exc:
        raise ArtifactError(f"{spec.file} belum tersedia. Pulihkan ekspor {spec.stage} dari runtime notebook.") from exc
    except (OSError, KeyError, ValueError, ImportError, BadZipFile) as exc:
        raise ArtifactError(f"Periksa {spec.file}. Pulihkan ekspor {spec.stage} dan manifest yang sesuai. {exc}") from exc
