# Session 7: your first dashboard page / 第一个仪表板页面
# Fill every ___  then run:  streamlit run app.py  (see the setup guide)
# Keep score.py and the CSV files in the same folder.  / 文件放在同一文件夹。

import pandas as pd
import streamlit as st

from score import score, weights

st.title("Sleep Lab: one night")

# 1. The viewer picks a night  / 选择一晚
night = st.sidebar.selectbox("Night", ["night 1","night 2"])

# night[-1] is the last character: "1" or "2"
flags = pd.read_csv(f"flags_night_{night[-1]}.csv",
                    parse_dates=["timestamp"], index_col="timestamp")

# 2. One big number: the score  / 显示分数
st.metric("Sleep score (0 to 100)", score(night))
st.write("Weights:", weights)

# 3. One timeline  / 时间线
st.line_chart(flags["motion_level"])                 # the movement column

# 4. How many boxes are awake?  / 清醒的时间段有几个？
st.write("Awake boxes:", int(flags["awake"].sum()), "of", len(flags))

# 5. Say what the score cannot show  / 说明分数不能说明什么
st.caption("A single score cannot show when awakenings happened or detailed movement/snoring patterns over time.")                           # text in quotes
