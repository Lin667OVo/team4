# SRH Sleep Lab — Data Analytics & Dashboard

A data analytics and visualization project for the **SRH Sleep Lab** (`WEBDEV210K_BE26WE`, Winter Semester 2026/27). The project cleans non-contact sleep sensor data, aligns observations on a unified time axis, computes sleep metrics and a transparent sleep-quality score, and presents findings through an interactive Streamlit dashboard.

> **Note:** This project explores sensor data patterns and sleep-related behavioral indicators; it is **not** a medical diagnostic tool. Where practice or synthetic datasets are used, results are intended for analytical and demonstration purposes.

---

## Project Structure

```text
sleeplab-team/
├── data/
│   ├── raw/          # 7 raw night files: sleep_night_1.csv to sleep_night_7.csv
│   ├── clean/        # Cleaned night datasets and cleaning logs
│   └── processed/    # Resampled / aligned epochs and summary feature tables
├── notebooks/        # Exploration and development notebooks (Sessions 3 to 6)
├── pipeline.py       # Main data cleaning, resampling/alignment, and feature pipeline
├── score.py          # Sleep-quality scoring rules and per-night score calculation
├── app.py            # Interactive Streamlit dashboard
├── requirements.txt  # Python dependencies
└── README.md         # Project documentation

```

## Setup & Usage
Install dependencies

## Bash
pip install -r requirements.txt

1.Prepare the data
Place sleep_night_1.csv through sleep_night_7.csv inside data/raw/.

1.Run the data pipeline & scoring
Bash
python pipeline.py
python score.py

1.Launch the dashboard
Bash
streamlit run app.py

## Methodology Overview
Data Cleaning & Logging: Identifies missing values (NaN, kept missing rather than fabricated), formatting/type issues (such as decimal commas or text timestamps), and out-of-range/impossible sensor readings (set to NaN while preserving valid fields in the same row), recording rules and affected row counts in a cleaning log.

Time Axis & Alignment: Converts timestamps to datetime, checks regular intervals/gaps/duplicates, aggregates data into fixed time windows (e.g., 5-minute boxes using appropriate summaries such as mean, max, or mode), and accounts for sensor sampling differences and clock offsets/tolerances when aligning sources.

Behavioral Rules & Night Metrics: Detects movement bursts/events via threshold rules, distinguishes sleep vs. wake windows using rolling context, and summarizes metrics such as time in bed, sleep duration, sleep efficiency, movement events, asleep heart rate/breathing averages, and snoring share.

Sleep-Quality Score: Combines key night metrics into a transparent, reproducible score for per-night and cross-night comparison.

## Limitations & Honest Boundaries
Correlation vs. Causation: Co-movement or correlation between variables (e.g., sound and snoring, or room temperature and humidity) does not prove causal effect.

Rule & Threshold Sensitivity: Movement thresholds, wake-window rules, and score weights reflect explicit analytical choices rather than clinical ground truth; changing rules changes detected events and durations.

Sensor & Data Limits: Missing blocks (e.g., signal dropouts), clock drift/offset, or synthetic/practice data limit how far conclusions can be generalized.

## Team & Responsibilities
YI CAO: Data cleaning and preparation; analysis of movement, breathing, heart rate, and room metrics.

LIN ZHANG: Sleep-quality score methodology and computation; interactive Streamlit dashboard.

YUNCHAO HU: Report, README.md (including limitations), and GitHub repository organization.
