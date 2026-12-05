from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "config" / "artifact_manifest.json"
MAIN_START = "2014-10-20"
DEV_END = "2025-12-31"
KEY = ["Horizon", "Model", "Scenario", "Target_Mode"]
METRICS = ["MAE", "RMSE", "MAPE_Pct", "R2", "Directional_Accuracy_Pct", "MAE_Skill_Pct"]
GROUPS = {
    "Historis": "Current_Rate Lag_1 Lag_3 Lag_5 Lag_10 Lag_20",
    "Tren": "MA_5 MA_10 MA_20 EMA_5 EMA_20",
    "Volatilitas": "STD_5 STD_20 Volatility_20",
    "Momentum": "Daily_Return ROC_5 RSI_14",
    "Kalender": "Day_of_Week Month Quarter",
    "Pemerintahan": "President_Era Government_Term Days_In_Office Election_Year Transition_Period First_100_Days",
}
FEATURES = " ".join(GROUPS.values()).split()
TARGETS = [f"Target{kind}_{h}" for h in (1, 5, 20) for kind in ("", "_Return", "_Date")]
TERM_STATS = ("Government_Term Start_Date End_Date Observations Initial_Rate Final_Rate Mean_Rate "
              "Change_Pct Annualized_Change_Pct Annualized_Volatility_Pct Max_Depreciation_Pct "
              "Strengthening_Days_Pct Weakening_Days_Pct Unchanged_Days_Pct").split()
NAVY, TEAL, SLATE = "#204A78", "#0E7490", "#64748B"
TERM_COLORS = {"Jokowi I": "#64748B", "Jokowi II": "#2563A6", "Prabowo I": "#795A9C"}
