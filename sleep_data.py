"""Loading, cleaning and sleep-quality scoring for the sleep-lab CSVs.

Everything the dashboard shows is computed here so it can be tested and
documented independently of Streamlit.
"""
from __future__ import annotations

import glob
import os
import re

import numpy as np
import pandas as pd

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

# ---------------------------------------------------------------- scoring ----
# Weights sum to 1.  Documented in the dashboard "Methodology" tab.
WEIGHTS = {
    "efficiency": 0.30,    # how much of the time in bed was actually asleep
    "latency": 0.10,       # how quickly sleep started
    "restlessness": 0.15,  # movement bursts per hour of sleep
    "snoring": 0.20,       # share of sleep minutes with snoring
    "cardio": 0.15,        # nocturnal heart-rate dip + normal breathing rate
    "environment": 0.10,   # temperature / humidity in comfort band
}

MOTION_WAKE = 0.15      # minute counts as "awake/moving" above this
MOTION_BURST = 0.30     # a movement burst (position change etc.)
ONSET_RUN = 10          # sleep onset = first run of this many calm minutes
TEMP_BAND = (17.0, 21.0)
HUM_BAND = (40.0, 60.0)
RR_NORMAL = (10.0, 20.0)


def _lin(x: float, bad: float, good: float) -> float:
    """Map x linearly so `bad`->0 and `good`->100 (clipped)."""
    if x is None or np.isnan(x):
        return np.nan
    return float(np.clip((x - bad) / (good - bad), 0, 1) * 100)


# --------------------------------------------------------------- cleaning ----
def clean_night(raw: pd.DataFrame, night: int) -> tuple[pd.DataFrame, dict]:
    """Return a cleaned frame (invalid readings -> NaN) and a cleaning log."""
    df = raw.copy()
    log: dict[str, int] = {}

    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df = df.sort_values("timestamp").drop_duplicates("timestamp").reset_index(drop=True)

    # heart_rate arrives as text, sometimes with a decimal comma ("59,1")
    hr_txt = df["heart_rate"].astype("string")
    log["heart_rate decimal-comma fixed"] = int(hr_txt.str.contains(",", na=False).sum())
    df["heart_rate"] = pd.to_numeric(hr_txt.str.replace(",", ".", regex=False), errors="coerce")

    log["sensor dropout minutes (all vitals missing)"] = int(df["heart_rate"].isna().sum())

    # Long runs of exact zeros in HR+RR+motion = sensor off the body, not sleep
    zero = (df["heart_rate"] == 0) & (df["resp_rate"] == 0) & (df["motion_level"] == 0)
    run_id = (zero != zero.shift()).cumsum()
    run_len = zero.groupby(run_id).transform("sum")
    long_zero = zero & (run_len >= 5)
    log["all-zero sensor-off minutes"] = int(long_zero.sum())
    df.loc[long_zero, ["heart_rate", "resp_rate", "motion_level"]] = np.nan

    # Physiologically impossible single readings
    bad_hr = (df["heart_rate"] < 30) | (df["heart_rate"] > 200)
    log["implausible heart rate (0 or >200)"] = int(bad_hr.sum())
    df.loc[bad_hr, "heart_rate"] = np.nan

    bad_rr = (df["resp_rate"] < 4) | (df["resp_rate"] > 40)
    log["implausible resp rate (0 or >40)"] = int(bad_rr.sum())
    df.loc[bad_rr, "resp_rate"] = np.nan

    # DS18B20-style error codes (-127, 85) and missing temperature
    bad_t = (df["temp_c"] < 5) | (df["temp_c"] > 40)
    log["temperature sensor errors (-127/85)"] = int(bad_t.sum())
    log["temperature missing"] = int(df["temp_c"].isna().sum())
    df.loc[bad_t, "temp_c"] = np.nan
    df["temp_c"] = df["temp_c"].interpolate(limit=3, limit_direction="both")

    # Microphone spikes (e.g. 140 dB) - impossible in a bedroom
    bad_snd = df["sound_db"] > 100
    log["sound spikes (>100 dB)"] = int(bad_snd.sum())
    df.loc[bad_snd, "sound_db"] = np.nan
    df["sound_db"] = df["sound_db"].interpolate(limit=2, limit_direction="both")

    # Short gaps (<=3 min) in physiology are interpolated for plotting;
    # longer gaps stay NaN and are excluded from the averages.
    df["hr_valid"] = df["heart_rate"].notna()
    for c in ("heart_rate", "resp_rate"):
        df[c + "_smooth"] = df[c].rolling(5, center=True, min_periods=2).median()

    df["posture"] = df["posture"].str.lower().str.strip()
    df["night"] = night
    df["minute"] = ((df["timestamp"] - df["timestamp"].iloc[0]).dt.total_seconds() // 60).astype(int)
    return df, log


# ------------------------------------------------------------- sleep state ---
def classify_sleep(df: pd.DataFrame) -> pd.DataFrame:
    """Add sleep/wake labels, sleep onset and a simple physiological stage proxy.

    No EEG is available, so 'stage' is a heuristic proxy from heart-rate and
    breathing relative to the night's own distribution:
        Wake  : in bed before onset, or motion above threshold
        Deep  : calm + HR and RR in lowest quartile of sleeping minutes
        Light : everything else asleep
    """
    d = df.copy()
    calm = d["motion_level"].fillna(0) < MOTION_WAKE
    # first minute starting a run of ONSET_RUN calm minutes (missing counts as calm)
    run = calm.rolling(ONSET_RUN).sum().shift(-(ONSET_RUN - 1))
    onset_candidates = d.index[run >= ONSET_RUN]
    onset = int(onset_candidates[0]) if len(onset_candidates) else 0
    d["after_onset"] = d.index >= onset

    awake_motion = d["motion_level"].fillna(0) >= MOTION_WAKE
    d["asleep"] = d["after_onset"] & ~awake_motion

    sl = d[d["asleep"]]
    hr_q = sl["heart_rate_smooth"].quantile(0.25)
    rr_q = sl["resp_rate_smooth"].quantile(0.25)
    deep = d["asleep"] & (d["heart_rate_smooth"] <= hr_q) & (d["resp_rate_smooth"] <= rr_q)
    d["stage"] = np.where(~d["asleep"], "Wake", np.where(deep, "Deep (proxy)", "Light"))
    d.attrs["onset_idx"] = onset
    return d


# ----------------------------------------------------------------- scoring ---
def score_night(d: pd.DataFrame) -> dict:
    onset = d.attrs["onset_idx"]
    tib = len(d)
    asleep_min = int(d["asleep"].sum())
    post = d[d["after_onset"]]

    efficiency = asleep_min / tib * 100
    latency = float(onset)  # minutes from recording start to sleep onset

    # movement bursts after onset: count rising edges above MOTION_BURST
    burst = (post["motion_level"].fillna(0) >= MOTION_BURST)
    bursts = int((burst & ~burst.shift(fill_value=False)).sum())
    hours = max(asleep_min / 60, 1e-9)
    bursts_per_h = bursts / hours

    snore_pct = float(post["snore_flag"].mean() * 100) if len(post) else np.nan

    # HR dip: pre-sleep awake HR vs mean sleeping HR
    pre_hr = d.loc[~d["after_onset"], "heart_rate"].mean()
    if np.isnan(pre_hr):
        pre_hr = d.loc[d["asleep"] == False, "heart_rate"].mean()  # noqa: E712
    sleep_hr = d.loc[d["asleep"], "heart_rate"].mean()
    hr_dip = (pre_hr - sleep_hr) / pre_hr * 100 if pre_hr and not np.isnan(pre_hr) else np.nan
    rr_sleep = d.loc[d["asleep"], "resp_rate"]
    rr_ok = float(rr_sleep.between(*RR_NORMAL).mean() * 100) if rr_sleep.notna().any() else np.nan

    temp_ok = float(d["temp_c"].dropna().between(*TEMP_BAND).mean() * 100)
    hum_ok = float(d["humidity_pct"].between(*HUM_BAND).mean() * 100)
    env_pct = np.nanmean([temp_ok, hum_ok])

    comp = {
        "efficiency": _lin(efficiency, 70, 92),       # <=70% ->0, >=92% ->100
        "latency": _lin(latency, 60, 15),             # >=60 min ->0, <=15 ->100
        "restlessness": _lin(bursts_per_h, 3.0, 0.5), # >=3/h ->0, <=0.5/h ->100
        "snoring": _lin(snore_pct, 40, 0),            # >=40% ->0, none ->100
        "cardio": np.nanmean([_lin(hr_dip, 0, 12), rr_ok]),
        "environment": env_pct,
    }
    total = float(sum(comp[k] * w for k, w in WEIGHTS.items() if not np.isnan(comp[k]))
                  / sum(w for k, w in WEIGHTS.items() if not np.isnan(comp[k])))

    stage_counts = d["stage"].value_counts()
    return {
        "score": round(total, 1),
        **{f"score_{k}": round(v, 1) for k, v in comp.items()},
        "time_in_bed_min": tib,
        "sleep_min": asleep_min,
        "sleep_h": round(asleep_min / 60, 2),
        "efficiency_pct": round(efficiency, 1),
        "onset_latency_min": int(latency),
        "movement_bursts": bursts,
        "bursts_per_h": round(bursts_per_h, 2),
        "snore_pct": round(snore_pct, 1),
        "snore_min": int(post["snore_flag"].sum()),
        "avg_hr_sleep": round(sleep_hr, 1),
        "min_hr": round(float(d["heart_rate_smooth"].min()), 1),
        "avg_rr_sleep": round(float(rr_sleep.mean()), 1),
        "hr_dip_pct": round(hr_dip, 1),
        "avg_temp": round(float(d["temp_c"].mean()), 2),
        "avg_humidity": round(float(d["humidity_pct"].mean()), 1),
        "avg_sound_db": round(float(d["sound_db"].mean()), 1),
        "deep_min": int(stage_counts.get("Deep (proxy)", 0)),
        "light_min": int(stage_counts.get("Light", 0)),
        "wake_min": int(stage_counts.get("Wake", 0)),
        "data_missing_min": int(d["heart_rate"].isna().sum()),
        "bed_time": d["timestamp"].iloc[0],
        "wake_time": d["timestamp"].iloc[-1],
        "main_posture": d["posture"].mode().iloc[0],
    }


def grade(score: float) -> str:
    return ("Excellent" if score >= 85 else "Good" if score >= 70
            else "Fair" if score >= 55 else "Poor")


# ------------------------------------------------------------------ loader ---
def load_all(data_dir: str = DATA_DIR):
    """Return (minute-level frame for all nights, per-night summary, cleaning log)."""
    files = sorted(glob.glob(os.path.join(data_dir, "sleep_night_*.csv")),
                   key=lambda p: int(re.search(r"night_(\d+)", p).group(1)))
    frames, rows, logs = [], [], []
    for f in files:
        n = int(re.search(r"night_(\d+)", f).group(1))
        raw = pd.read_csv(f, dtype={"heart_rate": str})
        clean, log = clean_night(raw, n)
        clean = classify_sleep(clean)
        s = score_night(clean)
        s.update(night=n, subject_id=raw["subject_id"].iloc[0],
                 date=clean["timestamp"].iloc[0].date())
        s["grade"] = grade(s["score"])
        frames.append(clean)
        rows.append(s)
        logs.append({"night": n, **log})
    summary = pd.DataFrame(rows).set_index("night", drop=False)
    return pd.concat(frames, ignore_index=True), summary, pd.DataFrame(logs).set_index("night")


if __name__ == "__main__":
    minute, summ, logs = load_all()
    pd.set_option("display.width", 250, "display.max_columns", 40)
    print(summ[["date", "score", "grade", "score_efficiency", "score_latency",
                "score_restlessness", "score_snoring", "score_cardio",
                "score_environment"]])
    print(summ[["sleep_h", "efficiency_pct", "onset_latency_min", "bursts_per_h",
                "snore_pct", "avg_hr_sleep", "hr_dip_pct", "deep_min", "light_min", "wake_min"]])
    print(logs.T)
