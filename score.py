# Session 7: score the night / 给一晚打分
# Fill every ___  then run this file.  / 填写每个 ___ ，然后运行本文件。
# Keep this file next to features_night_summary.csv  / 与该 CSV 放在同一文件夹。

import pandas as pd

features = pd.read_csv("features_night_summary.csv", index_col=0)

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
