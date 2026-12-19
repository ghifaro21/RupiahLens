"""Inferensi JISDOR memakai model dan definisi fitur hasil ekspor Colab."""

import pickletools
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import xgboost as xgb


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
PKL = ROOT / "pickle"


def load_model(name):
    path = PKL / f"{name}.pkl"
    try:
        return joblib.load(path)
    except xgb.core.XGBoostError as err:
        # Sebagian snapshot Linux tidak dapat memulihkan RNG di Windows.
        # Ambil bagian Model UBJSON dari snapshot yang sama, tanpa pelatihan ulang.
        if "input stream corrupted" not in str(err) or not name.startswith("xgboost"):
            raise
        for _, item, _ in pickletools.genops(path.read_bytes()):
            if isinstance(item, (bytes, bytearray)) and item.startswith(b"{L") and b"Model{" in item:
                model = xgb.XGBClassifier() if name.endswith("classifier") else xgb.XGBRegressor()
                model.load_model(bytearray(item[item.index(b"Model{") + 5 : -1]))
                model.set_params(n_jobs=1)
                return model
        raise


def make_features(history):
    """Semua jendela berhenti di tanggal acuan. Kolom target tidak dibaca."""
    price = history["Kurs"]
    daily = price.pct_change(fill_method=None) * 100
    features = pd.DataFrame({
        "Daily_Return": daily,
        "Return_3": price.pct_change(3, fill_method=None) * 100,
        "Jarak_SMA20": (price / price.rolling(20).mean() - 1) * 100,
        "Return_sebelumnya": daily.shift(1),
        "Day_of_Week": history["Tanggal"].dt.dayofweek,
        "Abs_return": daily.abs(),
    })
    for n in [5, 10, 20]:
        features[f"Volatility_{n}"] = daily.rolling(n).std()
    for n in [10, 20]:
        features[f"EMA_abs_{n}"] = daily.abs().ewm(span=n, adjust=False).mean()
    return features


def future_dates(last_date):
    """Hari publikasi sejak akhir dataset, menurut kalender libur nasional BI."""
    # www.bi.go.id/id/publikasi/Kalender/Documents/Kalender-Libur-BI-2026.pdf
    # www.bi.go.id/id/publikasi/Kalender/Documents/Kalender-Libur-BI-2027.pdf
    holidays = [
        "2026-12-24", "2026-12-25",
        "2027-01-01", "2027-01-05", "2027-02-05", "2027-02-06",
        "2027-03-08", "2027-03-09", "2027-03-10", "2027-03-11", "2027-03-12",
        "2027-03-15", "2027-03-25", "2027-03-26", "2027-03-28",
        "2027-05-01", "2027-05-06", "2027-05-17", "2027-05-18", "2027-05-19",
        "2027-05-20", "2027-06-01", "2027-06-06", "2027-08-15", "2027-08-17",
        "2027-12-24", "2027-12-25", "2027-12-26",
    ]
    end = max(pd.Timestamp("2027-12-31"), last_date + pd.DateOffset(months=6))
    return pd.bdate_range(last_date + pd.Timedelta(days=1), end, freq="C", holidays=holidays)


def project_prices(history, days, regressor, columns, weight, first):
    """Proyeksi rekursif. Setiap langkah berikutnya hanya memakai hasil sebelumnya."""
    prices = history["Kurs"].to_list() + [float(first)]
    weekdays = history["Tanggal"].dt.dayofweek.to_list() + days.dayofweek.to_list()
    regressor.set_params(n_jobs=1)
    for _ in days[1:]:
        # Keenam fitur regresi memakai paling banyak 20 observasi terakhir.
        window = np.array(prices[-20:])
        r = 100 * (window[1:] / window[:-1] - 1)
        inputs = {
            "Daily_Return": r[-1],
            "Return_3": 100 * (window[-1] / window[-4] - 1),
            "Jarak_SMA20": 100 * (window[-1] / window.mean() - 1),
            "Return_sebelumnya": r[-2],
            "Volatility_5": r[-5:].std(ddof=1),
            "Day_of_Week": weekdays[len(prices)-1],
        }
        row = pd.DataFrame([[inputs[c] for c in columns]], columns=columns)
        change = float(regressor.predict(row)[0])
        prices.append(prices[-1] * (1 + weight * change / 100))
    return prices[len(history):]


def forecast(history, features, meta, cols, algo, start, days):
    reg, clf = f"{algo}_regressor", f"{algo}_classifier"
    for name in [reg, clf]:
        if cols[name] != meta[name]["fitur"]:
            raise ValueError(f"Urutan fitur {name} berbeda dengan metadata model.")
    estimator = load_model(reg)
    weight = meta[reg]["bobot_perubahan"]
    change = estimator.predict(features.iloc[start:][cols[reg]]).astype(float)
    price = history["Kurs"].iloc[start:].to_numpy()
    predicted = price + price * change * weight / 100
    prob = load_model(clf).predict_proba(features.iloc[start:][cols[clf]])
    future = project_prices(history, days, estimator, cols[reg], weight, predicted[-1])
    return np.column_stack([predicted, prob]).tolist(), future


def evaluation(meta, dates, start):
    """Cocokkan periode dan metrik uji dengan versi model yang diekspor."""
    end = int(dates.searchsorted(pd.Timestamp(meta["data_terakhir"])))
    if (end >= len(dates) or dates.iat[end] != pd.Timestamp(meta["data_terakhir"])
            or dates.iat[start] != pd.Timestamp(meta["awal_test"])):
        raise ValueError("Tanggal awal atau akhir pengujian tidak ditemukan di cleaned_data.csv.")

    scores = pd.read_csv(DATA / "diagnostik_train_validasi_test.csv")
    checks = {"Regresi": "MAE", "Klasifikasi": "Macro F1"}
    selected = {}
    for model in meta["models"].values():
        task, scenario = model["tugas"], model["skenario"]
        metric = checks[task]
        row = scores[(scores.Tugas == task) & (scores.Skenario == scenario)]
        count = end - start + 1 - model["horizon"]
        if (len(row) != 1 or row.N.iat[0] != count
                or not np.isclose(row[metric].iat[0], model["testing"][metric])
                or not np.isclose(row["Rerata CV"].iat[0], model["validasi"]["Rerata CV"])):
            raise ValueError(f"Metrik {task} {scenario} tidak cocok. Gunakan CSV dan PKL dari ekspor yang sama.")
        selected.setdefault(task, []).append(scenario)
    return scores, selected


def dashboard_data():
    meta = joblib.load(PKL / "model_metadata.pkl")
    columns = joblib.load(PKL / "feature_columns.pkl")
    limits = joblib.load(PKL / "volatility_thresholds.pkl")
    history = pd.read_csv(DATA / "cleaned_data.csv", usecols=["Tanggal", "Kurs"])
    history["Tanggal"] = pd.to_datetime(history["Tanggal"], format="%Y-%m-%d")
    history = history.sort_values("Tanggal", ignore_index=True)
    dates, price = history["Tanggal"], history["Kurs"]
    if dates.isna().any() or dates.duplicated().any() or not (np.isfinite(price) & (price > 0)).all():
        raise ValueError("Periksa tanggal yang kosong atau duplikat, serta nilai kurs di cleaned_data.csv.")
    start = int(dates.searchsorted(pd.Timestamp(meta["awal_test"])))
    if start < 20 or len(history) - start < 6 or dates.iloc[0].date().isoformat() != meta["awal_riwayat"]:
        raise ValueError("Riwayat JISDOR belum memuat data pelatihan dan pengujian secara lengkap.")
    for model in meta["models"].values():
        if pd.Timestamp(model["akhir_target"]) >= dates.iloc[start]:
            raise ValueError("Tanggal simulasi harus sesudah target akhir pelatihan.")
    scores, selected = evaluation(meta, dates, start)
    features = make_features(history)
    forecasts, projections = {}, {}
    upcoming = future_dates(dates.iloc[-1])
    for key, algo in [("RF", "random_forest"), ("XGB", "xgboost")]:
        forecasts[key], projections[key] = forecast(
            history, features, meta["models"], columns, algo, start, upcoming
        )
    # Realisasi hanya untuk membandingkan hasil setelah inferensi.
    realized = features["Volatility_5"].iloc[start + 5:]
    classes = np.select([realized < limits["Q33"], realized > limits["Q67"]], [0, 2], default=1)
    return {
        "dates": dates.dt.strftime("%Y-%m-%d").tolist(),
        "upcoming": upcoming.strftime("%Y-%m-%d").tolist(),
        "projections": projections,
        "prices": price.tolist(),
        "start": start,
        "forecasts": forecasts,
        "actualRisk": classes.tolist(),
        "thresholds": [limits["Q33"], limits["Q67"]],
        "selected": selected,
        "winners": meta["pemenang_ml"],
        "scores": scores.astype(object).where(scores.notna(), None).to_dict("records"),
        "testEnd": meta["data_terakhir"],
    }
