# Sleep Lab - sleep-quality score and dashboard

Seven nights of bedside-sensor data -> one 0-100 score per night -> Streamlit dashboard.

## Pipeline (each step reads the output of the step before)
    data/raw/*.csv (1-minute)  --01_clean.py-->  data/clean/sleep_night_N_epochs.csv (5-minute boxes)
      --pipeline.py-->  data/processed/flags_night_N.csv + features_night_summary.csv
      --score.py-->  score per night  --app.py-->  dashboard
    analysis.py (optional): correlations and figures, reuses the rules of pipeline.py

## Folders
- data/raw/        original 1-minute night files (sleep_night_N.csv) - only needed for 01_clean.py
- data/clean/      cleaned 5-minute epochs (input of pipeline.py)
- data/processed/  output of pipeline.py
- figures/         output of analysis.py
- notebooks/       notebooks of Sessions 3-6

## Run
    pip install -r requirements.txt
    python 01_clean.py        # only if data/raw is filled; data/clean is already included
    python pipeline.py
    python score.py           # prints the 7 scores
    streamlit run app.py
    python analysis.py        # optional

## Method
- moving box: motion_level > 0.2; awake box: at least 2 of 3 neighbouring boxes moving
- features: sleep efficiency = asleep boxes / all boxes; snoring share = snoring boxes / asleep boxes
- score = 0.7 * points(efficiency, 70..95) + 0.3 * points(snoring, 50%..0%), points clipped to 0-100

## Limitations
- **Synthetic & Single-Subject Data:** All data is synthetic/fictional (Persona D, one person over 7 nights) and must be explicitly labeled as such in both the report and the dashboard; it does not prove what happened to a real person and is not a medical diagnosis.
- **Data Dropout in Night 3:** Night 3 has an approximately 50-minute data gap (02:33–05:11 reading as `0`), leaving only 89.6% valid vital-sign coverage (including 10 boxes without heart/breathing data that can be counted as asleep when motion is 0); conclusions for Night 3 should be treated with caution.
- **Correlation vs. Causation:** A correlation of 0.76 between breathing and heart rate only indicates co-movement (or shared drivers such as sleep stage shifts or brief awakenings), not that breathing drives heart rate; similarly, snoring vs. sound (0.78) reflects overlapping definitions and temperature vs. humidity (-0.98) reflects room physics rather than human physiology.
- **Pooled Cross-Night Correlation:** Calculating correlation across all seven nights pooled together (672 5-minute epochs) may be inflated by night-to-night differences, so per-night correlations are saved separately (`correlations_by_night.xlsx`).
- **5-Minute Aggregation & Score Scope:** Aggregating into 5-minute bins smooths out brief awakenings (the 2-of-3 rule spans a 15-minute window), and shifting the 5-minute grid origin can change sleep efficiency by about 4 percentage points—so 1–2 percentage point differences between nights should not be over-interpreted. In addition, the score uses only two features and no sleep stages.
- **Proxy Metrics:** Radar-detected movement is a proxy and does not necessarily equal being awake, and snoring is a binary flag (`0/1`) without loudness measurement.
