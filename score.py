# Session 7: score the night / 给一晚打分
# Fill every ___  then run this file.  / 填写每个 ___ ，然后运行本文件。
# Reads data/processed/features_night_summary.csv (made by pipeline.py)

import pandas as pd
from pathlib import Path

PROCESSED = Path(__file__).parent / "data" / "processed"

features = pd.read_csv(PROCESSED / "features_night_summary.csv", index_col=0)

# 1. Limits: (bad = 0 points, good = 100 points)  / 界限：（0 分, 100 分）
limits = {
    "sleep efficiency (%)": (70, 95),
    "snoring share asleep": (0.5, 0.0),   # bad = half of the sleep time snoring (0 pts); good = no snoring (100 pts)
}

# 2. Weights: they add up to 1  / 权重之和为 1
weights = {
    "sleep efficiency (%)": 0.7,          # reason: standard, validated headline measure of sleep quality; from motion = most reliable sensor
    "snoring share asleep": 0.3,          # reason: marks disturbed breathing, but comes from a noisy microphone threshold, so it counts less
}


# 3. Turn a value into points from 0 to 100  / 换算成 0 到 100 分
def points(value, bad, good):
    p = (value - bad) / (good - bad) * 100
    return min(max(p, 0), 100)


# 4. Add up weight times points  / 权重乘以分数再相加
def score(night):
    total = 0
    for name, weight in weights.items():
        bad, good = limits[name]
        total += weight * points(features.loc[name, night], bad, good)
    return round(total)


if __name__ == "__main__":
    assert abs(sum(weights.values()) - 1) < 1e-9, "weights must add up to 1"
    for night in features.columns:
        print(night, score(night))

# Session 7: your first dashboard page / 第一个仪表板页面
# Fill every ___  then run:  streamlit run app.py  (see the setup guide)
# Reads data/processed/ (run pipeline.py first).

import pandas as pd
import streamlit as st
from pathlib import Path

from score import score, weights, features, limits

PROCESSED = Path(__file__).parent / "data" / "processed"

st.title("Sleep Lab: seven nights")

# 1. The viewer picks a night  / 选择一晚
nights = [f"night {i}" for i in range(1, 8)]
night = st.sidebar.selectbox("Night", nights)

# night[-1] is the last character: "1" ... "7"
flags = pd.read_csv(PROCESSED / f"flags_night_{night[-1]}.csv",
                    parse_dates=["timestamp"], index_col="timestamp")

# 2. One big number: the score  / 显示分数
st.metric("Sleep score (0 to 100)", score(night))
st.write("Weights:", weights)

col1, col2, col3 = st.columns(3)
col1.metric("Sleep efficiency (%)", f"{features.loc['sleep efficiency (%)', night]:.1f}")
col2.metric("Snoring share asleep", f"{features.loc['snoring share asleep', night]:.0%}")
col3.metric("Total sleep time (h)", f"{features.loc['asleep (min)', night] / 60:.1f}")

# 3. One timeline  / 时间线
st.line_chart(flags["motion_level"])                # the movement column

# 4. How many boxes are awake?  / 清醒的时间段有几个？
st.write("Awake boxes:", int(flags["awake"].sum()), "of", len(flags))   # awake = 2 of 3 neighbouring boxes moving

# --- extra panels: compare all nights / 额外：七晚对比 ---
st.subheader("All seven nights")
st.bar_chart(pd.Series({n: score(n) for n in nights}, name="score"))

with st.expander("Night details (heart rate, breathing, snoring)"):
    st.line_chart(flags[["heart_rate", "resp_rate"]])
    st.line_chart(flags["sound_db"])
    st.write("Features of this night:", features[night])

# 5. Say what the score cannot show  / 说明分数不能说明什么
st.caption("The score uses only sleep efficiency and snoring from a bedside sensor: it is not a medical "
           "diagnosis, cannot tell light from deep sleep, and 7 nights of one person show no general rule.")  # text in quotes

with st.expander("Where do these numbers come from?"):
    st.write("Raw 1-minute data -> 01_clean.py -> data/clean/sleep_night_N_epochs.csv (5-minute boxes) -> "
             "pipeline.py -> data/processed/flags_night_N.csv + features_night_summary.csv -> score.py -> this page.")
    st.write("Awake box = at least 2 of 3 neighbouring boxes with motion_level > 0.2.")
    st.write("Limits (0 points, 100 points):", limits)
