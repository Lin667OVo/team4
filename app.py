# Session 7: your first dashboard page / 第一个仪表板页面
# Fill every ___  then run:  streamlit run app.py  (see the setup guide)
# Keep score.py and the CSV files in the same folder.  / 文件放在同一文件夹。

import pandas as pd
import streamlit as st

from score import score, weights, features, limits

st.title("Sleep Lab: seven nights")

# 1. The viewer picks a night  / 选择一晚
nights = [f"night {i}" for i in range(1, 8)]
night = st.sidebar.selectbox("Night", nights)

# night[-1] is the last character: "1" ... "7"
flags = pd.read_csv(f"flags_night_{night[-1]}.csv",
                    parse_dates=["timestamp"], index_col="timestamp")

# 2. One big number: the score  / 显示分数
st.metric("Sleep score (0 to 100)", score(night))
st.write("Weights:", weights)

col1, col2, col3 = st.columns(3)
col1.metric("Sleep efficiency (%)", f"{features.loc['sleep efficiency (%)', night]:.1f}")
col2.metric("Snoring share asleep", f"{features.loc['snoring share asleep', night]:.0%}")
col3.metric("Total sleep time (h)", f"{features.loc['total sleep time (h)', night]:.1f}")

# 3. One timeline  / 时间线
st.line_chart(flags["motion_level"])                # the movement column

# 4. How many boxes are awake?  / 清醒的时间段有几个？
st.write("Awake boxes:", int(flags["awake"].sum()), "of", len(flags))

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
    st.write("Raw: sleep_night_N_epochs.csv (one row per 5 minutes) -> build_features.py -> "
             "flags_night_N.csv + features_night_summary.csv -> score.py -> this page.")
    st.write("Limits (0 points, 100 points):", limits)
