import numpy as np
import pandas as pd

from config.settings import TERM_STATS


def ratio(numerator, denominator):
    return numerator / denominator if denominator else np.nan


def direction(change):
    if pd.isna(change):
        return "N/A"
    return "Melemah" if change > 0 else "Menguat" if change < 0 else "Tetap"


def term_statistics(frame):
    rows = []
    for term, part in frame.sort_values("Date").groupby("Government_Term", sort=False):
        rate = part.JISDOR
        start, end = part.Date.iloc[[0, -1]]
        returns = rate.pct_change().dropna()
        years = (end - start).days / 365.25
        multiple = rate.iloc[-1] / rate.iloc[0]
        rows.append([term, start, end, len(rate), rate.iloc[0], rate.iloc[-1], rate.mean(),
                     (multiple - 1) * 100 if len(rate) > 1 else np.nan,
                     (multiple ** (1 / years) - 1) * 100 if years else np.nan,
                     returns.std() * np.sqrt(252) * 100, (rate / rate.cummin() - 1).max() * 100,
                     (returns < 0).mean() * 100, (returns > 0).mean() * 100, (returns == 0).mean() * 100])
    return pd.DataFrame(rows, columns=TERM_STATS)


def period_change(rate):
    return (rate.iloc[-1] / rate.iloc[0] - 1) * 100 if len(rate) >= 2 else np.nan


def num(value, decimals=2):
    if pd.isna(value):
        return "N/A"
    return f"{value:,.{decimals}f}".translate(str.maketrans(",.", ".,"))


MONTHS = "Jan Feb Mar Apr Mei Jun Jul Agu Sep Okt Nov Des".split()


def date_id(value):
    day = pd.Timestamp(value)
    return f"{day.day} {MONTHS[day.month - 1]} {day.year}"
