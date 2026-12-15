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
