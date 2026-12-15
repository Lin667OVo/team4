"""Sleep Lab dashboard.  Run with:  streamlit run app.py"""
import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

import sleep_data as sd

st.set_page_config(page_title="Sleep Lab Dashboard", page_icon="🌙", layout="wide")

COMPONENT_LABELS = {
    "efficiency": "Sleep efficiency",
    "latency": "Sleep onset",
    "restlessness": "Restlessness",
    "snoring": "Snoring",
    "cardio": "Heart & breathing",
    "environment": "Room environment",
}
GRADE_COLORS = {"Excellent": "#2a9d8f", "Good": "#6a9fd8", "Fair": "#e9c46a", "Poor": "#e76f51"}
STAGE_COLORS = {"Wake": "#e76f51", "Light": "#8fb8de", "Deep (proxy)": "#1d4e89"}
POSTURE_COLORS = {"supine": "#4e79a7", "prone": "#f28e2b", "left": "#59a14f", "right": "#b07aa1"}


@st.cache_data(show_spinner="Loading and cleaning the 7 nights…")
def load():
    return sd.load_all()


minute, summary, clean_log = load()
summary = summary.copy()
summary["date"] = summary["date"].astype(str)
summary["night_label"] = "Night " + summary["night"].astype(str)

# ------------------------------------------------------------------ sidebar --
st.sidebar.title("🌙 Sleep Lab")
st.sidebar.caption("Subject: " + ", ".join(sorted(summary["subject_id"].unique())))
night = st.sidebar.selectbox(
    "Night to inspect", summary["night"].tolist(),
    format_func=lambda n: f"Night {n} · {summary.loc[n, 'date']}",
    index=len(summary) - 1,
)

st.sidebar.subheader("Score weights")
st.sidebar.caption("Adjust how much each component counts. Weights are re-normalised to 100%.")
raw_w = {k: st.sidebar.slider(COMPONENT_LABELS[k], 0, 50, int(v * 100), step=5)
         for k, v in sd.WEIGHTS.items()}
if sum(raw_w.values()) == 0:
    st.sidebar.error("All weights are zero – using defaults.")
    raw_w = {k: int(v * 100) for k, v in sd.WEIGHTS.items()}
wsum = sum(raw_w.values())
weights = {k: v / wsum for k, v in raw_w.items()}
if st.sidebar.button("Reset weights"):
    st.rerun()

# recompute total score with the user's weights
for k in weights:
    summary[f"score_{k}"] = summary[f"score_{k}"].astype(float)
summary["score"] = sum(summary[f"score_{k}"] * w for k, w in weights.items()).round(1)
summary["grade"] = summary["score"].apply(sd.grade)

row = summary.loc[night]
nd = minute[minute["night"] == night].copy()
nd["ts_end"] = nd["timestamp"] + pd.Timedelta(minutes=1)

# --------------------------------------------------------------------- tabs --
st.title("Sleep-quality dashboard")
tab_over, tab_night, tab_cmp, tab_env, tab_method = st.tabs(
    ["Overview", "Night detail", "Compare nights", "Room environment", "Method & data quality"]
)

# ================================================================= OVERVIEW ==
with tab_over:
    best = summary["score"].idxmax()
    worst = summary["score"].idxmin()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Average score (7 nights)", f"{summary['score'].mean():.1f} / 100")
    c2.metric("Best night", f"Night {best}", f"{summary.loc[best, 'score']:.1f}")
    c3.metric("Worst night", f"Night {worst}", f"{summary.loc[worst, 'score']:.1f}", delta_color="inverse")
    c4.metric("Avg sleep per night", f"{summary['sleep_h'].mean():.1f} h")

    st.subheader("Sleep score by night")
    bars = alt.Chart(summary).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
        x=alt.X("night_label:N", title=None, sort=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y("score:Q", title="Sleep score", scale=alt.Scale(domain=[0, 100])),
        color=alt.Color("grade:N", title="Grade",
                        scale=alt.Scale(domain=list(GRADE_COLORS), range=list(GRADE_COLORS.values()))),
        tooltip=["night_label", "date", "score", "grade", "sleep_h", "efficiency_pct", "snore_pct"],
    )
    labels = bars.mark_text(dy=-6, fontWeight="bold").encode(text=alt.Text("score:Q", format=".1f"))
    st.altair_chart((bars + labels).properties(height=320, width="container"))

    st.subheader("What drives each night's score?")
    comp_long = summary.melt(
        id_vars=["night_label"], value_vars=[f"score_{k}" for k in weights],
        var_name="component", value_name="value")
    comp_long["component"] = comp_long["component"].str.replace("score_", "").map(COMPONENT_LABELS)
    heat = alt.Chart(comp_long).mark_rect().encode(
        x=alt.X("night_label:N", title=None, sort=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y("component:N", title=None, sort=list(COMPONENT_LABELS.values())),
        color=alt.Color("value:Q", title="0–100", scale=alt.Scale(domain=[0, 100], scheme="redyellowgreen")),
        tooltip=["night_label", "component", alt.Tooltip("value:Q", format=".1f")],
    )
    txt = heat.mark_text(fontSize=12).encode(text=alt.Text("value:Q", format=".0f"), color=alt.value("black"))
    st.altair_chart((heat + txt).properties(height=250, width="container"))
    st.caption("Snoring and restlessness are what separate the nights; efficiency, heart/breathing "
               "and room environment are consistently high.")

    st.subheader("Summary table")
    show = summary[["night_label", "date", "score", "grade", "sleep_h", "efficiency_pct",
                    "onset_latency_min", "bursts_per_h", "snore_pct", "avg_hr_sleep",
                    "hr_dip_pct", "avg_rr_sleep", "avg_temp", "avg_humidity"]].rename(columns={
        "night_label": "Night", "date": "Date", "score": "Score", "grade": "Grade",
        "sleep_h": "Sleep (h)", "efficiency_pct": "Efficiency %", "onset_latency_min": "Latency (min)",
        "bursts_per_h": "Moves / h", "snore_pct": "Snoring %", "avg_hr_sleep": "HR asleep",
        "hr_dip_pct": "HR dip %", "avg_rr_sleep": "Resp rate", "avg_temp": "Temp °C",
        "avg_humidity": "Humidity %"})
    st.dataframe(show, hide_index=True)
    st.download_button("Download summary CSV", show.to_csv(index=False).encode("utf-8"),
                       "sleep_summary.csv", "text/csv")

# ============================================================== NIGHT DETAIL ==
with tab_night:
    st.subheader(f"Night {night} · {row['date']}  —  score {row['score']:.1f} ({row['grade']})")
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Sleep time", f"{row['sleep_h']:.1f} h", f"{row['efficiency_pct']:.0f}% efficiency", delta_color="off")
    k2.metric("Fell asleep after", f"{row['onset_latency_min']} min")
    k3.metric("Snoring", f"{row['snore_pct']:.0f}%", f"{row['snore_min']} min", delta_color="off")
    k4.metric("Movements / h", f"{row['bursts_per_h']:.1f}")
    k5.metric("Avg HR asleep", f"{row['avg_hr_sleep']:.0f} bpm", f"−{row['hr_dip_pct']:.0f}% vs awake", delta_color="off")

    x = alt.X("timestamp:T", title=None, axis=alt.Axis(format="%H:%M"))

    def line(col, title, color, domain=None):
        y = alt.Y(f"{col}:Q", title=title, scale=alt.Scale(domain=domain, zero=False) if domain else alt.Scale(zero=False))
        return alt.Chart(nd).mark_line(color=color, strokeWidth=1.5).encode(
            x=x, y=y, tooltip=[alt.Tooltip("timestamp:T", format="%H:%M"), alt.Tooltip(f"{col}:Q", format=".1f")]
        ).properties(height=140, width="container")

    stage = alt.Chart(nd).mark_rect().encode(
        x=x, x2="ts_end:T",
        y=alt.Y("stage:N", title=None, sort=["Wake", "Light", "Deep (proxy)"]),
        color=alt.Color("stage:N", legend=None,
                        scale=alt.Scale(domain=list(STAGE_COLORS), range=list(STAGE_COLORS.values()))),
        tooltip=[alt.Tooltip("timestamp:T", format="%H:%M"), "stage"],
    ).properties(height=90, width="container", title="Sleep state (heuristic proxy – see Method tab)")

    posture = alt.Chart(nd).mark_rect().encode(
        x=x, x2="ts_end:T",
        y=alt.Y("posture:N", title=None, sort=["supine", "prone", "left", "right"]),
        color=alt.Color("posture:N", legend=None,
                        scale=alt.Scale(domain=list(POSTURE_COLORS), range=list(POSTURE_COLORS.values()))),
        tooltip=[alt.Tooltip("timestamp:T", format="%H:%M"), "posture"],
    ).properties(height=100, width="container", title="Body posture")

    motion = alt.Chart(nd).mark_bar(color="#b5651d").encode(
        x=x, x2="ts_end:T", y=alt.Y("motion_level:Q", title="Motion", scale=alt.Scale(domain=[0, 1])),
        tooltip=[alt.Tooltip("timestamp:T", format="%H:%M"), alt.Tooltip("motion_level:Q", format=".2f")],
    ).properties(height=110, width="container", title="Movement")

    snore_band = alt.Chart(nd[nd["snore_flag"] == 1]).mark_rect(color="#e76f51", opacity=0.25).encode(
        x=x, x2="ts_end:T")
    sound = (line("sound_db", "Sound (dB)", "#6c757d") + snore_band).properties(
        title="Bedroom sound · red bands = snoring detected")

    st.altair_chart(alt.vconcat(
        stage, posture,
        line("heart_rate_smooth", "Heart rate (bpm)", "#d62828").properties(title="Heart rate (5-min rolling median)"),
        line("resp_rate_smooth", "Breaths / min", "#1d6fa5").properties(title="Breathing rate (5-min rolling median)"),
        motion, sound,
    ).resolve_scale(color="independent"))

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Time in each sleep state (minutes)**")
        sc = nd["stage"].value_counts().rename_axis("stage").reset_index(name="minutes")
        st.altair_chart(alt.Chart(sc).mark_bar().encode(
            x=alt.X("minutes:Q"), y=alt.Y("stage:N", sort=["Wake", "Light", "Deep (proxy)"], title=None),
            color=alt.Color("stage:N", legend=None,
                            scale=alt.Scale(domain=list(STAGE_COLORS), range=list(STAGE_COLORS.values()))),
            tooltip=["stage", "minutes"]).properties(height=140, width="container"))
    with c2:
        st.markdown("**Time in each posture (minutes)**")
        pc = nd["posture"].value_counts().rename_axis("posture").reset_index(name="minutes")
        st.altair_chart(alt.Chart(pc).mark_bar().encode(
            x=alt.X("minutes:Q"), y=alt.Y("posture:N", sort="-x", title=None),
            color=alt.Color("posture:N", legend=None,
                            scale=alt.Scale(domain=list(POSTURE_COLORS), range=list(POSTURE_COLORS.values()))),
            tooltip=["posture", "minutes"]).properties(height=140, width="container"))

    st.markdown("**Component scores vs. the 7-night average**")
    cmp_df = pd.DataFrame({
        "component": [COMPONENT_LABELS[k] for k in weights] * 2,
        "who": [f"Night {night}"] * len(weights) + ["7-night average"] * len(weights),
        "score": [row[f"score_{k}"] for k in weights] + [summary[f"score_{k}"].mean() for k in weights],
    })
    st.altair_chart(alt.Chart(cmp_df).mark_bar().encode(
        y=alt.Y("component:N", title=None, sort=list(COMPONENT_LABELS.values())),
        x=alt.X("score:Q", scale=alt.Scale(domain=[0, 100]), title="Score (0–100)"),
        yOffset="who:N", color=alt.Color("who:N", title=None),
        tooltip=["component", "who", alt.Tooltip("score:Q", format=".1f")],
    ).properties(height=260, width="container"))

# ============================================================ COMPARE NIGHTS ==
with tab_cmp:
    st.subheader("Compare nights")
    metric_opts = {
        "Sleep score": "score", "Sleep duration (h)": "sleep_h", "Sleep efficiency (%)": "efficiency_pct",
        "Onset latency (min)": "onset_latency_min", "Movements per hour": "bursts_per_h",
        "Snoring (% of sleep)": "snore_pct", "Avg heart rate asleep (bpm)": "avg_hr_sleep",
        "Lowest heart rate (bpm)": "min_hr", "HR dip vs awake (%)": "hr_dip_pct",
        "Avg breathing rate asleep": "avg_rr_sleep", "Deep-state minutes (proxy)": "deep_min",
        "Wake minutes": "wake_min", "Avg sound (dB)": "avg_sound_db",
    }
    chosen = st.multiselect("Metrics (each is drawn on its own panel)", list(metric_opts),
                            default=["Sleep score", "Snoring (% of sleep)", "Avg heart rate asleep (bpm)"])
    cols = st.columns(2)
    for i, name in enumerate(chosen):
        col = metric_opts[name]
        ch = alt.Chart(summary).mark_line(point=True, color="#1d4e89").encode(
            x=alt.X("night_label:N", title=None, sort=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y(f"{col}:Q", title=name, scale=alt.Scale(zero=False)),
            tooltip=["night_label", "date", alt.Tooltip(f"{col}:Q", format=".1f")],
        ).properties(height=220, width="container", title=name)
        cols[i % 2].altair_chart(ch)

    st.subheader("Posture mix per night")
    pm = minute.groupby(["night", "posture"]).size().reset_index(name="minutes")
    pm["night_label"] = "Night " + pm["night"].astype(str)
    st.altair_chart(alt.Chart(pm).mark_bar().encode(
        x=alt.X("night_label:N", title=None, sort=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y("minutes:Q", stack="normalize", title="Share of night"),
        color=alt.Color("posture:N", scale=alt.Scale(domain=list(POSTURE_COLORS), range=list(POSTURE_COLORS.values()))),
        tooltip=["night_label", "posture", "minutes"]).properties(height=280, width="container"))

    st.subheader("Does snoring depend on posture?")
    sn = minute[minute["after_onset"]].groupby("posture")["snore_flag"].agg(["mean", "size"]).reset_index()
    sn["snoring_pct"] = sn["mean"] * 100
    st.altair_chart(alt.Chart(sn).mark_bar().encode(
        x=alt.X("posture:N", title=None, sort="-y", axis=alt.Axis(labelAngle=0)),
        y=alt.Y("snoring_pct:Q", title="% of minutes snoring"),
        color=alt.Color("posture:N", legend=None,
                        scale=alt.Scale(domain=list(POSTURE_COLORS), range=list(POSTURE_COLORS.values()))),
        tooltip=["posture", alt.Tooltip("snoring_pct:Q", format=".1f"), alt.Tooltip("size:Q", title="minutes")],
    ).properties(height=260, width="container"))
    st.caption("All 7 nights pooled, minutes after sleep onset. Snoring is far more frequent on the back "
               "(supine, ~41 % of minutes) than in any other posture (~6–9 %).")

# ========================================================== ROOM ENVIRONMENT ==
with tab_env:
    st.subheader("Bedroom conditions")
    e1, e2, e3 = st.columns(3)
    e1.metric("Avg temperature", f"{summary['avg_temp'].mean():.1f} °C")
    e2.metric("Avg humidity", f"{summary['avg_humidity'].mean():.0f} %")
    e3.metric("Avg noise (incl. snoring)", f"{summary['avg_sound_db'].mean():.0f} dB")

    env_night = st.radio("Show", ["All nights", f"Selected night ({night})"], horizontal=True)
    ed = minute if env_night == "All nights" else nd
    ed = ed.copy()
    ed["night_label"] = "Night " + ed["night"].astype(str)
    if env_night == "All nights":
        # align nights on the same "minutes since lights-out" axis
        xe = alt.X("minute:Q", title="Minutes since recording start")
        color = alt.Color("night_label:N", title=None)
    else:
        xe = alt.X("timestamp:T", title=None, axis=alt.Axis(format="%H:%M"))
        color = alt.value("#1d4e89")
    for col, title, band in [("temp_c", "Temperature (°C)", sd.TEMP_BAND),
                             ("humidity_pct", "Humidity (%)", sd.HUM_BAND)]:
        d2 = ed.dropna(subset=[col])
        base = alt.Chart(d2).mark_line(strokeWidth=1.3).encode(
            x=xe, y=alt.Y(f"{col}:Q", title=title, scale=alt.Scale(zero=False)), color=color)
        st.altair_chart(base.properties(height=230, width="container", title=title))
    st.caption(f"Comfort bands used for scoring: temperature {sd.TEMP_BAND[0]:.0f}–{sd.TEMP_BAND[1]:.0f} °C, "
               f"humidity {sd.HUM_BAND[0]:.0f}–{sd.HUM_BAND[1]:.0f} %. The room cools ~1 °C and "
               "gets ~3 % more humid overnight on every night.")

    st.subheader("Room vs. sleep")
    sc = alt.Chart(summary).mark_circle(size=140).encode(
        x=alt.X("avg_temp:Q", title="Avg temperature (°C)", scale=alt.Scale(zero=False)),
        y=alt.Y("score:Q", title="Sleep score", scale=alt.Scale(zero=False)),
        color=alt.Color("grade:N", scale=alt.Scale(domain=list(GRADE_COLORS), range=list(GRADE_COLORS.values()))),
        tooltip=["night_label", "avg_temp", "avg_humidity", "score"])
    st.altair_chart(sc.properties(height=260, width="container"))
    st.caption("Only 7 nights from one subject – temperature barely varies, so no environmental "
               "effect on the score can be concluded.")

# ================================================================== METHOD ===
with tab_method:
    st.subheader("How the sleep score is built")
    st.markdown(
        "The score is a weighted average (0–100) of six components. No reference formula was "
        "provided, so these are our own domain-informed thresholds. **You can change the weights "
        "in the sidebar.**")
    mt = pd.DataFrame([
        ["Sleep efficiency", "asleep minutes ÷ time in bed", "≤70 % → 0, ≥92 % → 100", sd.WEIGHTS["efficiency"]],
        ["Sleep onset", "minutes until 10 consecutive calm minutes", "≥60 min → 0, ≤15 min → 100", sd.WEIGHTS["latency"]],
        ["Restlessness", f"movement bursts (motion ≥ {sd.MOTION_BURST}) per hour asleep", "≥3/h → 0, ≤0.5/h → 100", sd.WEIGHTS["restlessness"]],
        ["Snoring", "share of minutes after onset with snore_flag = 1", "≥40 % → 0, none → 100", sd.WEIGHTS["snoring"]],
        ["Heart & breathing", "nocturnal HR dip vs pre-sleep (avg with % of sleep minutes with RR 10–20)", "dip ≤0 % → 0, ≥12 % → 100", sd.WEIGHTS["cardio"]],
        ["Room environment", "% of minutes with temp 17–21 °C and humidity 40–60 %", "share in band", sd.WEIGHTS["environment"]],
    ], columns=["Component", "Measured as", "Mapping to 0–100", "Default weight"])
    st.dataframe(mt, hide_index=True)
    st.markdown(
        "**Grades:** Excellent ≥ 85 · Good 70–84 · Fair 55–69 · Poor < 55.\n\n"
        "**Sleep vs. wake:** a minute is *awake* before sleep onset or when motion ≥ "
        f"{sd.MOTION_WAKE}. **Sleep state** (Light / Deep) is only a *proxy* – deep = calm minutes where both "
        "heart rate and breathing are in the lowest quarter of that night. There is no EEG, so these are "
        "not clinical sleep stages.")

    st.subheader("Data cleaning applied")
    st.dataframe(clean_log.T)
    st.markdown(
        "- `heart_rate` was stored as text; decimal commas (`59,1`) converted to numbers.\n"
        "- Identical 15-minute blocks of missing vitals per night (3 sensor dropouts) are left empty and "
        "excluded from averages; they are not counted as awake.\n"
        "- Night 3 has a 60-minute run of exact zeros in HR, breathing and motion → treated as sensor-off, set to missing.\n"
        "- Single impossible values (HR 248 or 0, breathing 0, 140 dB noise) removed.\n"
        "- Temperature codes −127 and 85 are sensor error values → removed; gaps ≤ 3 min interpolated.")

    st.subheader("Limitations")
    st.markdown(
        "- One subject, seven nights – scores describe this person's week, not a population norm.\n"
        "- Thresholds are heuristic and not clinically validated; weights are adjustable for that reason.\n"
        "- Missing minutes after sleep onset count as asleep unless motion says otherwise, so nights with "
        "dropouts (esp. Night 3) have slightly less reliable efficiency/restlessness figures.\n"
        "- Not a medical device; persistent loud snoring is worth discussing with a doctor.")
