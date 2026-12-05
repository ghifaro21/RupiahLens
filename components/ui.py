import plotly.graph_objects as go
import streamlit as st

from config.settings import NAVY, TEAL, SLATE
from utils.analytics import date_id
from utils.loaders import ArtifactError, load


def title(text, subtitle):
    st.title(text, anchor=False)
    st.caption(subtitle)


def chart(fig, ylabel="", height=420, hover="closest"):
    fig.update_layout(template="plotly_white", height=height, autosize=True,
                      colorway=[NAVY, TEAL, SLATE, "#795A9C", "#B45309"],
                      margin=dict(t=18, l=6, r=14, b=12), separators=",.",
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family="Arial, sans-serif", size=13, color="#243B50"),
                      hovermode=hover, legend=dict(orientation="h", yanchor="top", y=-0.18))
    fig.update_xaxes(automargin=True, showgrid=False)
    fig.update_yaxes(automargin=True, gridcolor="#DCE3EA", title_text=ylabel or None)
    if ylabel == "IDR/USD" and fig.layout.yaxis.tickformat is None:
        fig.update_yaxes(tickformat=",.0f")
    if fig.layout.xaxis.rangeslider.visible:
        fig.update_layout(legend=dict(y=1.02, yanchor="bottom"), margin_t=34)
    st.plotly_chart(fig, width="stretch", theme=None, config={"displaylogo": False, "responsive": True})


def line(frame, x, cols):
    fig = go.Figure()
    for col in cols:
        fig.add_scatter(x=frame[x], y=frame[col], name=col, mode="lines" if len(frame)>1 else "markers")
    return fig


def evidence(frame, label, name):
    with st.expander(label):
        st.dataframe(frame, hide_index=True, width="stretch")
        st.download_button("Unduh CSV", frame.to_csv(index=False).encode("utf-8-sig"),
                           file_name=f"{name}.csv", mime="text/csv", key=f"download_{name}",
                           on_click="ignore")


def note(observed, meaning, limit, source):
    st.markdown(f"**Apa yang terlihat** · {observed}\n\n**Mengapa relevan** · {meaning}")
    st.caption(f"Batas interpretasi · {limit}  |  Sumber · {source}")


def metrics(items):
    with st.container(horizontal=True, gap="small"):
        for label, value in items:
            st.metric(label, value, width=162)


def reset(prefix):
    def clear():
        for key in list(st.session_state):
            if key.startswith(prefix + "_") and key != prefix + "_reset":
                del st.session_state[key]
    st.button("Atur ulang filter", on_click=clear, key=prefix + "_reset")


def dates(frame, col, key, start=None):
    first, last = frame[col].min().date(), frame[col].max().date()
    bounds = st.date_input("Rentang tanggal", value=(start or first, last), min_value=first,
                           max_value=last, key=key, format="DD/MM/YYYY")
    if len(bounds) != 2:
        st.info("Pilih tanggal awal dan akhir untuk menampilkan rentang.")
        st.stop()
    return frame[frame[col].between(str(bounds[0]), str(bounds[1]))].copy()


def nonempty(frame):
    if frame.empty:
        st.info("Tidak ada observasi pada pilihan ini. Perluas rentang atau pilih periode lain.")
        st.stop()


def scope(frame, date="Date"):
    return f"{date_id(frame[date].min())} – {date_id(frame[date].max())} · {len(frame):,} observasi".replace(",", ".")


def optional(name):
    try:
        return load(name)
    except ArtifactError as exc:
        st.warning(str(exc))
        return None


def required(name):
    frame = optional(name)
    if frame is None:
        st.stop()
    return frame
