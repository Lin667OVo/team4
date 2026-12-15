# Sleep Lab Dashboard (Persona D: Jonas, 52)

> **Synthetic Data Notice:** All sensor and sleep datasets in this project are **synthetic data** generated for coursework analysis and demonstration purposes. They do not represent clinical medical records or real-world diagnoses.

## Project Overview

This repository contains the data cleaning pipeline, heuristic sleep-quality scoring module, and interactive Streamlit dashboard for exploring one week of synthetic sleep-lab recordings for **Jonas** (age 52, school teacher, usual bedtime ~22:45 across Mon 30 Nov – Sun 06 Dec).

## Repository Structure

```text
.
├── app.py              # Interactive Streamlit dashboard
├── sleep_data.py       # Data loading, cleaning, sleep-state proxy, and scoring logic
├── requirements.txt    # Python dependencies
├── persona_card.md     # Persona context, schedule, and assignment rules
├── README.md           # Project documentation and limitations
└── data/
    ├── sleep_night_1.csv
    ├── sleep_night_2.csv
    ├── sleep_night_3.csv
    ├── sleep_night_4.csv
    ├── sleep_night_5.csv
    ├── sleep_night_6.csv
    └── sleep_night_7.csv

```

## Setup & How to Run
Install dependencies:

## Bash
pip install -r requirements.txt
Launch the dashboard from the repository root:

## Bash
streamlit run app.py
(You can also run python sleep_data.py to inspect summary tables and cleaning logs in the terminal.)

## Methodology & Cleaning Summary
Cleaning (sleep_data.py): Converts comma decimals in heart_rate (e.g., 59,1 -> 59.1), removes duplicates, marks multi-minute all-zero runs (>= 5 minutes across HR, breathing, and motion) and physiologically out-of-range readings as missing (NaN), cleans sensor error codes/spikes in temperature (-127 / 85 or outside 5–40 °C) and sound (> 100 dB), interpolates short gaps (<= 3 min for temperature, <= 2 min for sound), and computes 5-minute rolling medians for heart and breathing rates.

## Sleep State & Scoring: Identifies sleep onset after 10 consecutive calm minutes (motion_level < 0.15), labels Wake / Light / Deep (proxy) without clinical EEG, and combines six heuristic components (efficiency, latency, restlessness, snoring, cardio, environment) with user-adjustable weights in the sidebar.

## Key Findings & Limitations
Preliminary findings (from available nights 1–5; add nights 6–7 for the full week): Night 3 has the highest score (91.5) but includes a 60-minute all-zero sensor-off run (77 total missing minutes vs. 17 on Nights 1–2 and 4–5); Nights 4 and 5 show longer sleep onset latency (42 and 33 min vs. 13–16 min on Nights 1–3); Night 5 shows higher asleep heart rate (62.7 bpm) and a smaller HR dip (11.3%); Night 1 has a higher snoring share (19.1%).

## Limitations: Synthetic data from a single individual over one week; no clinical EEG or ground-truth event diary; heuristic thresholds and missing-data handling mean claims must be paired with charts, numbers, and uncertainty rather than treated as proven causes.
