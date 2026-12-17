# -*- coding: utf-8 -*-
"""
STEP 2 - Pipeline / 流水线: 5-minute epochs -> awake flags + night features
(the awake rule and the feature list are the team's rules from 02_analysis, Session 6)

Input : data/clean/sleep_night_N_epochs.csv
Output: data/processed/flags_night_N.csv           one row per 5-minute box + moving / awake / dropout   (app.py)
        data/processed/features_night_summary.csv  wide table: rows = features, columns = "night 1".."night 7" (score.py)
        data/processed/night_features.csv          long table, one row per night (all features, incl. main posture)
Run   : python pipeline.py
"""

from pathlib import Path
import pandas as pd

ROOT = Path(__file__).parent
CLEAN_DIR = ROOT / "data" / "clean"
PROCESSED_DIR = ROOT / "data" / "processed"
NIGHTS = range(1, 8)

MOTION_THRESHOLD = 0.2   # a box is "moving" if motion_level > 0.2
WINDOW, NEED = 3, 2      # awake = at least 2 of 3 neighbouring boxes moving (one lone movement is not awake)


def load(i):
    return pd.read_csv(CLEAN_DIR / f"sleep_night_{i}_epochs.csv",
                       parse_dates=["timestamp"], index_col="timestamp")


def flag(e):
    """Return (moving, event starts, awake) as boolean Series."""
    moving = e["motion_level"] > MOTION_THRESHOLD
    starts = moving & ~moving.shift(fill_value=False)
    near = moving.astype(int).rolling(WINDOW, center=True, min_periods=1).sum()
    awake = near >= NEED
    return moving, starts, awake


def features(e, i):
    moving, starts, awake = flag(e)
    asleep = e[~awake]
    valid = e["resp_rate"].notna() & e["heart_rate"].notna()
    miss = (~valid).astype(int)
    runs = miss.groupby((miss != miss.shift()).cumsum()).sum()
    longest_gap = int(runs.max()) * 5 if len(runs) else 0
    return {
        "night": i,
        "time in bed (min)": len(e) * 5,
        "valid vitals (%)": round(valid.mean() * 100, 1),
        "longest gap without vitals (min)": longest_gap,
        "movement events": int(starts.sum()),
        "awake (min)": int(awake.sum()) * 5,
        "sleep efficiency (%)": round(len(asleep) / len(e) * 100, 1),
        "asleep (min)": len(asleep) * 5,
        "heart rate asleep (bpm)": round(asleep["heart_rate"].mean(), 1),
        "breathing asleep (per min)": round(asleep["resp_rate"].mean(), 1),
        "snoring share asleep": round(asleep["snore_flag"].mean(), 2),
        "hr variability asleep (sd)": round(asleep["heart_rate"].std(), 1),
        "room temp mean (C)": round(e["temp_c"].mean(), 2),
        "humidity mean (%)": round(e["humidity_pct"].mean(), 1),
        "sound mean (dB)": round(e["sound_db"].mean(), 1),
        "main posture": e["posture"].mode().iloc[0] if len(e["posture"].mode()) else "",
    }


def main():
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    nights = {i: load(i) for i in NIGHTS}

    for i in NIGHTS:
        moving, starts, awake = flag(nights[i])
        out = nights[i].copy()
        out["moving"] = moving.astype(int)
        out["awake"] = awake.astype(int)
        out["dropout"] = (out["resp_rate"].isna() | out["heart_rate"].isna()).astype(int)
        out.to_csv(PROCESSED_DIR / f"flags_night_{i}.csv")

    feats = pd.DataFrame([features(nights[i], i) for i in NIGHTS])
    feats.to_csv(PROCESSED_DIR / "night_features.csv", index=False)

    # wide table for score.py (numbers only: the text column "main posture" would turn every value into text)
    wide = feats.drop(columns=["night", "main posture"]).T
    wide.columns = [f"night {i}" for i in NIGHTS]
    wide.to_csv(PROCESSED_DIR / "features_night_summary.csv")

    print(wide.to_string())
    print("\nwritten to", PROCESSED_DIR)


if __name__ == "__main__":
    main()
