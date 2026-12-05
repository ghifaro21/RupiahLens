import plotly.express as px
import streamlit as st

from components.ui import required, chart, evidence, nonempty, note, reset, scope, title
from config.settings import DEV_END, MAIN_START, TERM_COLORS
from utils.analytics import num, term_statistics

title("Periode pemerintahan", "Perbandingan deskriptif kurs dan return dalam setiap masa pengamatan")
period = st.radio("Cakupan statistik", ["Development", "Seluruh periode penelitian"], horizontal=True, key="era_scope")
frame = required("clean").query("Date >= @MAIN_START").copy()
if period == "Development":
    frame = frame[frame.Date <= DEV_END]
    stats = required("era")
else:
    stats = term_statistics(frame)
options = frame.Government_Term.unique().tolist()
terms = st.multiselect("Periode yang dibandingkan", options, default=options, key="era_terms")
frame = frame[frame.Government_Term.isin(terms)].copy()
stats = stats[stats.Government_Term.isin(terms)]
reset("era")
nonempty(frame)
st.caption(f"{period} · {scope(frame)}")
st.subheader("Bagaimana lintasan kurs di setiap periode?")
indexed = st.toggle("Indeks awal periode = 100", key="era_index")
group = frame.groupby("Government_Term", sort=False)
frame["Publikasi"] = group.cumcount() + 1
frame["Indeks"] = frame.JISDOR / group.JISDOR.transform("first") * 100
frame["Return_Pct"] = group.JISDOR.pct_change() * 100
chart(px.line(frame, x="Publikasi" if indexed else "Date", y="Indeks" if indexed else "JISDOR",
              color="Government_Term", color_discrete_map=TERM_COLORS, hover_data=["Date"],
              labels={"Government_Term": "Periode", "Date": "Tanggal"}), "Indeks" if indexed else "IDR/USD")
note(f"{len(stats)} periode mencakup {num(stats.Observations.sum(), 0)} observasi. Panjang periode berkisar {num(stats.Observations.min(), 0)}–{num(stats.Observations.max(), 0)} publikasi.",
     "Indeks menyamakan titik awal setiap periode. Laju tahunan memperhitungkan perbedaan durasi.",
     "Periode terakhir berakhir pada cutoff studi. Tren waktu dan kebijakan tidak dapat dipisahkan dalam perbandingan ini.",
     "rupiahlens_government_eda.csv (development) · preprocessed_jisdor.csv (seluruh periode)")
st.subheader("Bagaimana laju dan sebaran perubahannya?")
show = st.radio("Ukuran perbandingan", ["Perubahan tahunan", "Volatilitas tahunan", "Sebaran return", "Proporsi arah"],
                horizontal=True, key="era_measure")
if show == "Sebaran return":
    plot = px.box(frame.dropna(subset="Return_Pct"), x="Government_Term", y="Return_Pct",
                  color="Government_Term", color_discrete_map=TERM_COLORS, labels={"Government_Term": "Periode"})
    caption = "Return intra-periode memakai publikasi kedua dan seterusnya."
elif show == "Proporsi arah":
    shares = stats.melt(id_vars="Government_Term", value_vars=["Strengthening_Days_Pct", "Unchanged_Days_Pct", "Weakening_Days_Pct"],
                        var_name="Arah", value_name="Proporsi")
    shares["Arah"] = shares.Arah.map({"Strengthening_Days_Pct": "Menguat", "Unchanged_Days_Pct": "Tetap", "Weakening_Days_Pct": "Melemah"})
    plot = px.bar(shares, x="Government_Term", y="Proporsi", color="Arah", barmode="stack", labels={"Government_Term": "Periode"})
    caption = "Setiap batang menggunakan N−1 return intra-periode sebagai penyebut."
else:
    measure = "Annualized_Change_Pct" if show == "Perubahan tahunan" else "Annualized_Volatility_Pct"
    plot = px.bar(stats, x="Government_Term", y=measure, color="Government_Term", color_discrete_map=TERM_COLORS,
                  hover_data=["Observations"], labels={"Government_Term": "Periode"})
    caption = "Perubahan tahunan = ((akhir/awal)^(365,25/jumlah hari) − 1) × 100. Volatilitas tahunan = simpangan baku sampel return × √252 × 100."
chart(plot, "%", 340)
st.caption(caption + " Depresiasi maksimum dihitung dari kurs dibagi minimum berjalan dikurangi satu.")
evidence(stats, "Statistik lengkap per periode", "statistik_periode")
evidence(frame, "Observasi dan return intra-periode", "observasi_periode")
