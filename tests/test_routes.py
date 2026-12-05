import unittest
import tempfile
from shutil import copyfile
from unittest.mock import patch
from datetime import date
from pathlib import Path

from streamlit.testing.v1 import AppTest

from config.settings import ROOT
from config.contracts import REGISTRY


def route(slug):
    return AppTest.from_file(str(ROOT / "app.py"), default_timeout=45).run().switch_page(f"pages/{slug}.py").run()


class AppRoutes(unittest.TestCase):
    def assert_healthy(self, app):
        self.assertFalse(list(app.exception), [e.message for e in app.exception])
        self.assertFalse(list(app.warning), [e.value for e in app.warning])

    def test_normal_entrypoints(self):
        for page in sorted((ROOT/"pages").glob("*.py")):
            with self.subTest(page=page.stem):
                app = route(page.stem)
                self.assert_healthy(app)
                self.assertEqual(len(app.title), 1)
                self.assertGreater(len(app.get("download_button")), 0)
                if page.stem != "methodology":
                    self.assertGreater(len(app.get("plotly_chart")), 0)

    def test_market_filters_and_reset(self):
        app = route("market_overview")
        app.radio(key="market_preset").set_value("1 bulan").run()
        self.assertEqual(app.date_input(key="market_dates_1 bulan").value, (date(2026,10,30), date(2026,11,30)))
        app.date_input(key="market_dates_1 bulan").set_value((date(2026,11,30), date(2026,11,30))).run()
        self.assertTrue(any("N/A" in obj.value for obj in app.markdown))
        app.multiselect(key="market_terms").set_value([]).run()
        self.assertTrue(any("Tidak ada observasi" in obj.value for obj in app.info))
        app.button(key="market_reset").click().run()
        self.assert_healthy(app)
        self.assertEqual(len(app.metric), 4)
        self.assertEqual(app.radio(key="market_preset").value, "1 tahun")
        app.checkbox(key="market_shade").check().run()
        app.multiselect(key="market_ma").set_value(["MA_5", "MA_20"]).run()
        app.radio(key="market_detail").set_value("Volatilitas 20 observasi").run()
        self.assert_healthy(app)

    def test_recovery_with_only_forecast_csv(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            relative = REGISTRY["forecast"].file
            destination = root / relative
            destination.parent.mkdir(parents=True)
            copyfile(ROOT / relative, destination)
            with patch("utils.loaders.ROOT", root), patch("utils.forecasting.ROOT", root):
                app = route("exchange_rate_forecast")
                self.assertFalse(list(app.exception))
                self.assertIn("18.392,000", [m.value for m in app.metric])
                self.assertTrue(any("Mode snapshot" in item.value for item in app.caption))
                destination.unlink()
                app.run()
                self.assertFalse(list(app.exception))
                self.assertTrue(any(relative in w.value for w in app.warning))

    def test_era_and_explorer(self):
        app = route("government_era")
        app.radio(key="era_scope").set_value("Seluruh periode penelitian").run()
        app.toggle(key="era_index").set_value(True).run()
        for name in ["Volatilitas tahunan", "Sebaran return", "Proporsi arah"]:
            app.radio(key="era_measure").set_value(name).run()
            self.assert_healthy(app)
        app.multiselect(key="era_terms").set_value(["Prabowo I"]).run()
        self.assertTrue(any("505 observasi" in obj.value for obj in app.caption))
        app = route("data_explorer")
        for name in app.selectbox(key="explore_source").options:
            app.selectbox(key="explore_source").set_value(name).run()
            self.assert_healthy(app)

    def test_eda_and_features(self):
        app = route("preprocessing_eda")
        app.radio(key="eda_tab").set_value("Distribusi dan outlier").run()
        app.slider(key="eda_bins").set_value(55).run()
        self.assert_healthy(app)
        app.radio(key="eda_tab").set_value("Stasioneritas dan korelasi").run()
        self.assertTrue(any("0,27122" in obj.value for obj in app.markdown))
        app.radio(key="eda_corr").set_value("PACF").run()
        app.selectbox(key="eda_series").set_value("Daily_Return").run()
        self.assert_healthy(app)
        app = route("feature_engineering")
        app.selectbox(key="feat_group").set_value("Pemerintahan").run()
        app.selectbox(key="feat_name").set_value("Government_Term").run()
        app.date_input(key="feat_date").set_value(date(2026,11,29)).run()
        self.assertTrue(any("tidak memiliki publikasi" in obj.value for obj in app.info))
        app.date_input(key="feat_date").set_value(date(2026,11,27)).run()
        self.assert_healthy(app)

    def test_evaluation_modes(self):
        app = route("model_evaluation")
        for metric in ["RMSE", "MAPE_Pct", "R2", "Directional_Accuracy_Pct", "MAE_Skill_Pct"]:
            app.selectbox(key="eval_metric").set_value(metric).run()
            self.assert_healthy(app)
        app.radio(key="eval_dataset").set_value("Validation").run()
        app.radio(key="eval_view").set_value("Backtest dan residual").run()
        app.selectbox(key="eval_model").set_value("Ridge · B · Return").run()
        for view in app.selectbox(key="eval_diagnostic").options:
            app.selectbox(key="eval_diagnostic").set_value(view).run()
            self.assert_healthy(app)
        app.radio(key="eval_view").set_value("Fitting dan split").run()
        self.assert_healthy(app)

    def test_pairs_and_forecast(self):
        app = route("government_feature_evaluation")
        app.radio(key="gov_dataset").set_value("Validation").run()
        app.multiselect(key="gov_models").set_value(["Ridge"]).run()
        app.multiselect(key="gov_modes").set_value(["Level"]).run()
        self.assert_healthy(app)
        app = route("exchange_rate_forecast")
        self.assertTrue(any("18.305–18.479" in obj.value for obj in app.markdown))
        app.radio(key="fx_role").set_value("Best ML").run()
        app.radio(key="fx_history").set_value(30).run()
        self.assert_healthy(app)
        self.assertTrue(any("N/A" in obj.value for obj in app.markdown))
        self.assertFalse(any("18.305–18.479" in obj.value for obj in app.markdown))
        self.assertIn("18.390,785", [obj.value for obj in app.metric])
