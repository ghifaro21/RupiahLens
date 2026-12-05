import numpy as np
import pandas as pd
import streamlit as st
from statsmodels.tsa.stattools import acf, adfuller, pacf

from utils.loaders import ArtifactError


@st.cache_data(show_spinner=False, max_entries=30)
def diagnostics(values, lag):
    series = values.dropna()
    if len(series) < 12 or series.nunique() < 2 or lag < 1 or lag >= len(series) // 2:
        raise ArtifactError("Sampel terlalu pendek atau konstan untuk ADF dan korelasi lag.")
    result = adfuller(series, autolag="AIC", result_object=False)
    tables = []
    for name, method, options in [("ACF", acf, {}), ("PACF", pacf, {"method": "ywm"})]:
        coef, ci = method(series, nlags=lag, alpha=.05, result_object=False, **options)
        tables.append(pd.DataFrame({"Statistik": name, "Lag": np.arange(1, lag+1), "Koefisien": coef[1:],
                                    "Bawah": ci[1:, 0] - coef[1:], "Atas": ci[1:, 1] - coef[1:]}))
    return result[:4], pd.concat(tables, ignore_index=True)
