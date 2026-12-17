[README.md](https://github.com/user-attachments/files/36519287/README.md)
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
- limits: two features only, no sleep stages, not a diagnosis, 7 nights of one person;
  night 3 has 10 boxes without heart/breathing data (counted as asleep because motion is 0)
