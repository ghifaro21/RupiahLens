"""Expected notebook export schemas, unique keys and stages."""
from dataclasses import dataclass

from config.settings import FEATURES, KEY, METRICS, TARGETS, TERM_STATS


@dataclass(frozen=True)
class Contract:
    file: str
    columns: tuple
    key: tuple
    stage: str


def spec(path, columns, key, stage):
    return Contract(path, tuple(columns.split() if isinstance(columns, str) else columns),
                    tuple(key.split() if isinstance(key, str) else key), stage)


def export(folder, name, columns, key, stage):
    return spec(f"data/{folder}/rupiahlens_{name}.csv", columns, key, stage)


TERM = "President_Era Government_Term Start_Date End_Date"
ELECTION = "Election_Year Election_Date Inauguration_Date"
CV = "CV_Train_MAE CV_MAE CV_MAE_SD CV_Gap Validation_MAE Best_Params".split()
REGISTRY = {
    "raw": spec("data/raw/Kurs_JISDOR.xlsx", "NO Tanggal Kurs", "Tanggal", "S1"),
    "terms_raw": spec("data/reference/goverment_period.csv", TERM, "Government_Term", "S1"),
    "elections_raw": spec("data/reference/election_calendar.csv", ELECTION, "Election_Year", "S1"),
    "terms": spec("data/reference/government_period_clean.csv", TERM, "Government_Term", "S5"),
    "elections": spec("data/reference/election_calendar_clean.csv", ELECTION, "Election_Year", "S5"),
    "clean": spec("data/processed/preprocessed_jisdor.csv", "Date JISDOR President_Era Government_Term", "Date", "S5"),
    "features": export("processed", "features", ["Date", "JISDOR", *FEATURES, *TARGETS], "Date", "S7"),
    "latest": export("processed", "latest_features", ["Date", *FEATURES], "Date", "S7"),
    "catalog": export("processed", "feature_list", "Feature Group", "Feature", "S7"),
    "era": export("eda", "government_eda", TERM_STATS, "Government_Term", "S6"),
    "splits": export("evaluation", "split_summary", "Horizon Dataset Observations First_Origin Last_Origin Last_Target", "Horizon Dataset", "S8"),
    "grid": export("evaluation", "gridsearch_all", KEY + "params mean_train_score mean_test_score std_test_score rank_test_score".split(), KEY + ["params"], "S8"),
    "best": export("evaluation", "gridsearch_best", KEY + CV, KEY, "S8"),
    "arima": export("evaluation", "arima_tuning", "Horizon Order Validation_MAE Status", "Horizon Order", "S8"),
    "selection": export("evaluation", "validation_selection", KEY + ["MAE"], KEY, "S8"),
    "metrics": export("evaluation", "model_evaluation", ["Dataset", *KEY, "N", *METRICS, "Champion"], ["Dataset", *KEY], "S9"),
    "pred": export("evaluation", "predictions", ["Dataset", *KEY, "Date", "Target_Date", "Current_Rate", "Actual", "Predicted", "Residual"], ["Dataset", *KEY, "Date"], "S9"),
    "fitting": export("evaluation", "fitting_analysis", KEY + CV + ["Naive_CV_MAE", "CV_Skill_Pct", "Gap_Pct_of_CV"], KEY, "S9"),
    "pairs": export("evaluation", "government_comparison", "Dataset Horizon Model Target_Mode MAE_Without_Gov MAE_With_Gov Improvement_IDR Improvement_Pct", "Dataset Horizon Model Target_Mode", "S9"),
    "forecast": export("forecast", "forecast", KEY + "Origin_Date Current_Rate Forecast_Rate Change_IDR Change_Pct Direction Champion".split(), KEY + ["Origin_Date"], "S10"),
    "interval": export("forecast", "forecast_interval", "Horizon Origin_Date Forecast_Rate Error_Quantile Lower Upper Nominal_Level_Pct Historical_Test_Coverage_Pct", "Horizon Origin_Date", "S10"),
    "training": export("forecast", "forecast_training", KEY + ["Fit_N", "Fit_Cutoff"], KEY, "S10"),
    "origin": export("forecast", "forecast_origin", ["Date", *FEATURES], "Date", "S10"),
}
BUNDLES = {
    "evaluation_bundle": "models/evaluation/rupiahlens_evaluation_models.joblib",
    "forecast_bundle": "models/forecasting/rupiahlens_forecasting_models.joblib",
}
