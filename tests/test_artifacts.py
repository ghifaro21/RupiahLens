import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

from config.contracts import REGISTRY
from config.settings import DEV_END, FEATURES, KEY, MAIN_START, METRICS
from utils.analytics import direction, period_change, ratio, term_statistics
from utils.evaluation import config_rows, confusion, match_rows, paired_results, scores, winners
from utils.forecasting import bundle_gate, dispatch, interval_for, validate_points
from utils.loaders import ArtifactError, _read, digest, load, parse


class LocalExports(unittest.TestCase):
    def test_inventory_from_other_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            old = os.getcwd()
            try:
                os.chdir(temp)
                for name in REGISTRY:
                    with self.subTest(name=name):
                        self.assertGreater(len(load(name)), 0)
            finally:
                os.chdir(old)

    def test_raw_and_scopes(self):
        clean, raw, features = load("clean"), load("raw"), load("features")
        observed = raw.set_index("Tanggal").sort_index().Kurs.str.replace(".", "", regex=False).str.replace(",", ".", regex=False).astype(float)
        np.testing.assert_array_equal(clean.Date, observed.index)
        np.testing.assert_allclose(clean.JISDOR, observed)
        dev = features[features.Date <= DEV_END]
        main = clean[clean.Date >= MAIN_START]
        self.assertEqual((len(raw), len(clean)-len(main), len(main), len(dev)), (3277, 343, 2934, 2715))
        self.assertEqual(main.Government_Term.value_counts()["Prabowo I"], 505)
        self.assertEqual(dev.Government_Term.value_counts()["Prabowo I"], 286)
        stats = term_statistics(dev).reset_index(drop=True)
        pd.testing.assert_frame_equal(stats, load("era"), check_dtype=False)
        self.assertTrue(term_statistics(dev.head(1)).Annualized_Volatility_Pct.isna().all())
        self.assertTrue(np.isnan(period_change(dev.JISDOR.head(1))))
        self.assertEqual([direction(x) for x in [-1, 0, 1]], ["Menguat", "Tetap", "Melemah"])

    def test_feature_alignment_and_origin(self):
        features = load("features")
        self.assertEqual(load("catalog").Feature.tolist(), FEATURES)
        for h in (1, 5, 20):
            np.testing.assert_allclose(features[f"Target_{h}"], features.JISDOR.shift(-h), equal_nan=True)
            pd.testing.assert_series_equal(features[f"Target_Date_{h}"], features.Date.shift(-h), check_names=False)
            np.testing.assert_allclose(features[f"Target_Return_{h}"], features.JISDOR.shift(-h)/features.JISDOR-1, atol=1e-12, equal_nan=True)
        np.testing.assert_allclose(features.Daily_Return, features.JISDOR / features.Lag_1-1, atol=1e-12)
        actual = features[["Date", *FEATURES]].tail(1).reset_index(drop=True)
        pd.testing.assert_frame_equal(load("origin"), actual)
        pd.testing.assert_frame_equal(load("latest"), actual)

    def test_split_alignment(self):
        features = load("features")
        for row in load("splits").itertuples():
            date = features[f"Target_Date_{row.Horizon}"]
            frame = features[features.Date.between(row.First_Origin, row.Last_Origin) & (date <= row.Last_Target)]
            self.assertEqual(len(frame), row.Observations)
            self.assertEqual(frame[f"Target_Date_{row.Horizon}"].max(), row.Last_Target)
        for h, rows in load("splits").groupby("Horizon"):
            rows = rows.set_index("Dataset")
            self.assertLess(rows.loc["Train", "Last_Target"], rows.loc["Validation", "First_Origin"])
            self.assertLess(rows.loc["Development", "Last_Target"], rows.loc["Test", "First_Origin"])

    def test_recalculate_every_official_metric(self):
        predictions, metrics, features = load("pred"), load("metrics"), load("features").set_index("Date")
        for _, row in metrics.iterrows():
            key = tuple(row[KEY])
            partition = predictions[predictions.Dataset == row.Dataset]
            frame = match_rows(config_rows(partition, key), config_rows(partition, (row.Horizon, "Naive", "A", "Level")))
            source = features.loc[frame.Date]
            self.assertTrue((frame.Date < frame.Target_Date).all())
            np.testing.assert_array_equal(frame.Target_Date, source[f"Target_Date_{row.Horizon}"])
            np.testing.assert_allclose(frame.Actual, source[f"Target_{row.Horizon}"])
            np.testing.assert_allclose(frame.Current_Rate, frame.Baseline)
            np.testing.assert_allclose(frame.Current_Rate, source.JISDOR)
            np.testing.assert_allclose(frame.Residual, frame.Actual-frame.Predicted, atol=1e-9)
            recalculated = scores(frame)
            with self.subTest(key=key, dataset=row.Dataset):
                np.testing.assert_allclose([recalculated[x] for x in METRICS], row[METRICS].astype(float), atol=1e-9)
                self.assertEqual(recalculated["N"], row.N)
                self.assertEqual(confusion(frame).to_numpy().sum(), row.N)
            self.assertEqual(row.Champion, key == winners(load("selection"), row.Horizon)[0])

    def test_pairs_require_same_dates(self):
        pred, pairs = load("pred"), load("pairs")
        matched = paired_results(pairs, pred)
        test = matched[matched.Dataset == "Test"]
        self.assertEqual(((test.Improvement_IDR>0).sum(), (test.Improvement_IDR<0).sum()), (3, 3))
        corrupt = pred.drop(pred[(pred.Dataset=="Test") & (pred.Scenario=="C")].index[0])
        with self.assertRaises(ArtifactError):
            paired_results(pairs, corrupt)

    def test_snapshot_and_interval_from_residuals(self):
        points = load("forecast")
        self.assertEqual(points.Horizon.unique().tolist(), [1])
        champion, ml = winners(load("selection"), 1)
        self.assertEqual(champion, (1, "Naive", "A", "Level"))
        self.assertEqual(ml, (1, "Ridge", "B", "Level"))
        validate_points(points, load("origin"))
        for _, row in points.iterrows():
            self.assertEqual(tuple(row[KEY]), champion if row.Champion else ml)
            band = interval_for(row, load("interval"))
            self.assertEqual(band is None, not row.Champion)
            if band is not None:
                pred = config_rows(load("pred"), champion)
                val = pred[pred.Dataset == "Validation"].Residual.abs()
                test = pred[pred.Dataset == "Test"].Residual.abs()
                radius = np.quantile(val, band.Nominal_Level_Pct / 100, method="higher")
                self.assertAlmostEqual(radius, band.Error_Quantile)
                self.assertAlmostEqual((test <= radius).mean()*100, band.Historical_Test_Coverage_Pct)

    def test_bad_imports_and_cache(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "split.csv"
            with self.assertRaises(FileNotFoundError):
                parse(path, "splits")
            frame = load("splits")
            for bad in [frame.drop(columns="Horizon"), pd.concat([frame, frame]), frame.assign(First_Origin="bad date")]:
                bad.to_csv(path, index=False)
                with self.assertRaises(ValueError):
                    parse(path, "splits")
            load("metrics").assign(Champion="maybe").to_csv(path, index=False)
            with self.assertRaises(ArtifactError):
                parse(path, "metrics")
            frame.to_csv(path, index=False)
            checksum = digest(path)
            result = _read("splits", str(path), 1, path.stat().st_size, checksum)
            self.assertEqual(len(result), 4)
            frame.head(1).to_csv(path, index=False)
            with self.assertRaises(ArtifactError):
                _read("splits", str(path), 2, path.stat().st_size, checksum)
            self.assertEqual(len(_read("splits", str(path), 2, path.stat().st_size, digest(path))), 1)

    def test_zero_denominator_and_signed_skill(self):
        frame = pd.DataFrame(dict(Current_Rate=[100.,100.], Actual=[100.,100.], Predicted=[100.,100.], Baseline=[100.,100.]))
        self.assertTrue(np.isnan(scores(frame)["MAE_Skill_Pct"]))
        self.assertTrue(np.isnan(scores(frame)["R2"]))
        self.assertTrue(np.isnan(ratio(1,0)))
        frame.Actual = [99., 101.]
        self.assertEqual(scores(frame.assign(Predicted=frame.Actual))["MAE_Skill_Pct"], 100)
        self.assertLess(scores(frame.assign(Predicted=150.))["MAE_Skill_Pct"], 0)

    def test_dispatch_without_loading_pickle(self):
        origin = load("origin")
        naive, ridge, ret = (1,"Naive","A","Level"), (1,"Ridge","B","Level"), (1,"Ridge","B","Return")
        class Estimator:
            def __init__(self, value):
                self.value = value

            def predict(self, frame):
                assert frame.columns.tolist() == FEATURES[:-6]
                return [self.value]

        bundle = dict(models={naive: None, ridge: Estimator(18000.), ret: Estimator(-.01)}, horizons=[1],
                      fit_cutoff=str(origin.Date.iloc[0].date()), scenarios={"B":FEATURES[:-6]})
        self.assertEqual(dispatch(bundle, naive, origin), origin.Current_Rate.iloc[0])
        self.assertEqual(dispatch(bundle, ridge, origin), 18000.)
        self.assertAlmostEqual(dispatch(bundle, ret, origin), origin.Current_Rate.iloc[0]*.99)
        for key, bad in [((5,"Naive","A","Level"), origin), (ridge, origin.assign(Lag_1=np.nan)),
                         (ridge, origin.assign(Lag_1="rusak")),
                         (naive, origin.assign(Date=pd.Timestamp("2020-01-01")))]:
            with self.assertRaises(ArtifactError):
                dispatch(bundle, key, bad)
        with self.assertRaises(ArtifactError):
            dispatch(dict(bundle, scenarios={"B":list(reversed(FEATURES[:-6]))}), ridge, origin)

    def test_unverified_bundle_gate(self):
        with patch("utils.forecasting.manifest", return_value={"artifacts": {"forecast_bundle": {"trusted_runtime": {}}}}):
            self.assertIsNotNone(bundle_gate())
