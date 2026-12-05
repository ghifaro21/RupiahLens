import importlib.metadata
import logging
import platform
import warnings

import numpy as np
import pandas as pd
import streamlit as st

from config.contracts import BUNDLES
from config.settings import FEATURES, KEY, ROOT
from utils.analytics import direction
from utils.loaders import ArtifactError, digest, manifest

LOG = logging.getLogger(__name__)
REQUIRED = {"python", "numpy", "pandas", "scipy", "joblib", "scikit-learn"}


def bundle_gate():
    entry = manifest()["artifacts"]["forecast_bundle"]
    path = ROOT / BUNDLES["forecast_bundle"]
    if not path.is_file():
        return "Salin rupiahlens_forecasting_models.joblib dari ekspor S10."
    versions = entry.get("trusted_runtime", {})
    if not REQUIRED.issubset(versions):
        return "Versi runtime pelatihan belum terverifikasi. Cocokkan pip freeze dan versi Python dari runtime S10."
    for name, expected in versions.items():
        try:
            actual = platform.python_version() if name == "python" else importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            actual = "belum terpasang"
        if actual != expected:
            return f"Versi {name} lokal {actual}, runtime pelatihan {expected}."
    if digest(path) != entry["sha256"]:
        return "Checksum bundle forecasting berbeda dari ekspor yang disetujui."
    return None


@st.cache_resource(show_spinner=False)
def _trusted_bundle(checksum):
    import joblib
    path = ROOT / BUNDLES["forecast_bundle"]
    try:
        with path.open("rb") as handle:
            import hashlib
            if hashlib.file_digest(handle, "sha256").hexdigest() != checksum:
                raise ArtifactError("Checksum bundle forecasting berubah.")
            handle.seek(0)
            with warnings.catch_warnings():
                warnings.simplefilter("error", category=UserWarning)
                return joblib.load(handle)
    except Exception as exc:
        LOG.exception("Gagal membaca bundle forecasting.")
        raise ArtifactError("Bundle tidak kompatibel. Gunakan snapshot dan periksa runtime S10.") from exc


def dispatch(bundle, key, origin):
    horizon, model, scenario, mode = key
    if len(origin) != 1 or pd.Timestamp(bundle["fit_cutoff"]) != origin.Date.iloc[0]:
        raise ArtifactError("Origin harus sama dengan cutoff fit bundle.")
    if horizon not in bundle["horizons"] or key not in bundle["models"]:
        raise ArtifactError("Konfigurasi atau horizon tidak tersedia pada bundle forecasting.")
    rate = float(origin.Current_Rate.iloc[0])
    if not np.isfinite(rate) or rate <= 0:
        raise ArtifactError("Current_Rate tidak valid.")
    estimator = bundle["models"][key]
    if model == "Naive":
        return rate
    if model == "ARIMA":
        pred = np.asarray(estimator.forecast(steps=horizon))[-1]
    else:
        cols = list(bundle["scenarios"][scenario])
        expected = FEATURES if scenario == "C" else FEATURES[:-6]
        if cols != expected or not set(cols).issubset(origin):
            raise ArtifactError("Urutan atau nama fitur bundle berbeda dari S7.")
        inputs = origin[cols]
        numeric = inputs.drop(columns=["President_Era", "Government_Term"], errors="ignore")
        if (inputs.isna().any().any() or not numeric.dtypes.map(pd.api.types.is_numeric_dtype).all()
                or not np.isfinite(numeric).all().all()):
            raise ArtifactError("Nilai fitur origin tidak lengkap atau tidak hingga.")
        pred = estimator.predict(inputs)[0]
        if mode == "Return":
            pred = rate * (1 + pred)
    if not np.isfinite(pred) or pred <= 0:
        raise ArtifactError("Hasil inferensi di luar domain kurs.")
    return float(pred)


def recompute(row, origin):
    reason = bundle_gate()
    if reason:
        raise ArtifactError(reason)
    bundle = _trusted_bundle(manifest()["artifacts"]["forecast_bundle"]["sha256"])
    key = tuple(row[KEY])
    try:
        role = "champions" if row.Champion else "ml_champions"
        if tuple(bundle[role][key[0]]) != key or row.Origin_Date != origin.Date.iloc[0]:
            raise ArtifactError("Konfigurasi champion atau origin berbeda dari snapshot.")
        value = dispatch(bundle, key, origin)
    except ArtifactError:
        raise
    except Exception as exc:
        LOG.exception("Gagal menghitung ulang forecast.")
        raise ArtifactError("Periksa struktur bundle dan kompatibilitas estimator S10.") from exc
    if not np.isclose(value, row.Forecast_Rate, rtol=1e-6, atol=1e-8):
        raise ArtifactError("Inferensi berbeda dari snapshot. Periksa versi dan urutan fitur.")
    return value


def interval_for(row, intervals):
    if not row.Champion:
        return None
    same = intervals[(intervals.Horizon == row.Horizon) & (intervals.Origin_Date == row.Origin_Date)]
    if same.empty:
        return None
    band = same.iloc[0]
    if (not np.isclose(band.Forecast_Rate, row.Forecast_Rate) or
        not np.isclose(band.Lower, max(0, row.Forecast_Rate - band.Error_Quantile)) or
        not np.isclose(band.Upper, row.Forecast_Rate + band.Error_Quantile)):
        raise ArtifactError("Rentang empiris tidak konsisten dengan forecast champion.")
    return band


def validate_points(points, origin):
    if len(origin) != 1 or not points.Origin_Date.eq(origin.Date.iloc[0]).all():
        raise ArtifactError("Tanggal snapshot berbeda dari baris origin S10.")
    change = points.Forecast_Rate - points.Current_Rate
    if (not np.allclose(points.Current_Rate, origin.Current_Rate.iloc[0]) or
        not np.allclose(points.Change_IDR, change) or
        not np.allclose(points.Change_Pct, change / points.Current_Rate * 100) or
        not points.Direction.eq(change.map(direction)).all()):
        raise ArtifactError("Perubahan atau arah kurs berbeda dari ekspor origin.")
