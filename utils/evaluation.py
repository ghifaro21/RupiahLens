import numpy as np
import pandas as pd

from config.settings import KEY
from utils.analytics import ratio
from utils.loaders import ArtifactError


def config_rows(frame, key):
    mask = pd.Series(True, index=frame.index)
    for col, value in zip(KEY, key, strict=True):
        mask &= frame[col].eq(value)
    return frame.loc[mask]


def winners(selection, horizon):
    rank = selection[selection.Horizon == horizon].sort_values("MAE", kind="stable")
    if rank.empty:
        raise ArtifactError(f"Seleksi validation H{horizon} kosong.")
    ml = rank[rank.Scenario.isin(["B", "C"])]
    return tuple(rank.iloc[0][KEY]), tuple(ml.iloc[0][KEY]) if len(ml) else None


def match_rows(left, right, label="Baseline"):
    cols = ["Dataset", "Horizon", "Date", "Target_Date", "Current_Rate", "Actual"]
    if left.empty or right.empty or left.duplicated(cols).any() or right.duplicated(cols).any():
        raise ArtifactError(f"{label} memerlukan satu prediksi per origin dan konfigurasi.")
    pair = left.merge(right[cols + ["Predicted"]].rename(columns={"Predicted": label}),
                      on=cols, how="outer", validate="one_to_one", indicator=True)
    if not pair._merge.eq("both").all():
        raise ArtifactError(f"Tanggal, target, atau kurs {label} tidak cocok dengan model.")
    return pair.drop(columns="_merge").sort_values("Target_Date")


def scores(frame):
    actual, current, pred = frame.Actual, frame.Current_Rate, frame.Predicted
    if frame.empty or (actual <= 0).any():
        raise ArtifactError("Metrik memerlukan target positif dan sedikitnya satu observasi.")
    err = actual - pred
    mae = err.abs().mean()
    baseline = (actual - frame.Baseline).abs().mean()
    return dict(N=len(frame), MAE=mae, RMSE=np.sqrt((err ** 2).mean()),
                MAPE_Pct=(err.abs() / actual).mean() * 100,
                R2=1 - ratio((err ** 2).sum(), ((actual - actual.mean()) ** 2).sum()),
                Directional_Accuracy_Pct=(np.sign(actual-current) == np.sign(pred-current)).mean()*100,
                MAE_Skill_Pct=(1 - ratio(mae, baseline))*100)


def confusion(frame):
    actual = np.sign(frame.Actual - frame.Current_Rate)
    pred = np.sign(frame.Predicted - frame.Current_Rate)
    labels = ["Menguat", "Tetap", "Melemah"]
    return pd.crosstab(actual, pred).reindex(index=[-1, 0, 1], columns=[-1, 0, 1], fill_value=0).set_axis(labels).set_axis(labels, axis=1)


def paired_results(pairs, predictions):
    results = []
    for row in pairs.itertuples(index=False):
        subset = predictions[predictions.Dataset == row.Dataset]
        key = (row.Horizon, row.Model, "B", row.Target_Mode)
        matched = match_rows(config_rows(subset, key),
                             config_rows(subset, (row.Horizon, row.Model, "C", row.Target_Mode)), "Dengan")
        mae_b = (matched.Actual - matched.Predicted).abs().mean()
        mae_c = (matched.Actual - matched.Dengan).abs().mean()
        delta = mae_b - mae_c
        expected = [mae_b, mae_c, delta, 100 * ratio(delta, mae_b)]
        recorded = [row.MAE_Without_Gov, row.MAE_With_Gov, row.Improvement_IDR, row.Improvement_Pct]
        if not np.allclose(expected, recorded, equal_nan=True):
            raise ArtifactError("Perbandingan B/C tidak cocok dengan residual berpasangan.")
        results.append({**row._asdict(), "N": len(matched)})
    return pd.DataFrame(results)
