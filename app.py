import streamlit as st

from config.settings import ROOT
from utils.analytics import date_id
from utils.loaders import ArtifactError, manifest

st.set_page_config(page_title="RupiahLens AI", page_icon=str(ROOT / "assets/icons/rupiah.png"), layout="wide")
st.logo(str(ROOT / "assets/images/wordmark.png"), size="medium",
        icon_image=str(ROOT / "assets/icons/rupiah.png"))

SECTIONS = {
    "Market Intelligence": [("market_overview", "Ringkasan pasar"), ("government_era", "Periode pemerintahan")],
    "Research Pipeline": [("data_explorer", "Eksplorasi data"), ("preprocessing_eda", "Preprocessing & EDA"),
                          ("feature_engineering", "Rekayasa fitur")],
    "Model Intelligence": [("model_evaluation", "Evaluasi model"), ("government_feature_evaluation", "Evaluasi fitur pemerintahan"),
                           ("exchange_rate_forecast", "Prediksi kurs")],
    "Documentation": [("methodology", "Metodologi")],
}
try:
    cutoff = manifest()["artifacts"]["clean"].get("coverage", {}).get("Date", [None, None])[1]
    if cutoff:
        st.sidebar.caption(f"JISDOR · Data hingga {date_id(cutoff)}")
except (ArtifactError, KeyError):
    st.sidebar.caption("Periksa manifest artefak.")
pages = {section: [st.Page(f"pages/{slug}.py", title=label,
                          default=(slug == "market_overview"), url_path=slug)
                   for slug, label in entries] for section, entries in SECTIONS.items()}
try:
    st.navigation(pages, expanded=True).run()
except ArtifactError as exc:
    st.warning(str(exc))
st.divider()
st.caption("RupiahLens AI — proyek akademik berbasis JISDOR BI; bukan aplikasi resmi Bank Indonesia.")
