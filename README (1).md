# Germany Energy Transition Dashboard + Grid Dispatch Simulation

A two-part interactive app built in Python + Streamlit.

---

## What's Inside

### Tab 1 — Energy Dashboard
- Annual generation mix (2010–2024): Solar, Wind, Coal, Gas, Nuclear, Hydro
- Spot price trends vs renewable penetration (merit order effect visualised)
- The Duck Curve — net load 2015 vs 2024
- Battery storage growth vs 2030 targets

### Tab 2 — Grid Dispatch Simulation
- Configurable battery (capacity, power rating, C-rate)
- Configurable solar + wind generation assets
- Three dispatch strategies: Price Optimised, Renewables First, CO2 Minimised
- Season selector (Summer / Winter / Spring-Autumn)
- Live results: RE share, daily net saving, curtailment, CO2 intensity, SOC range
- Hourly dispatch chart: generation stack, battery charge/discharge, demand, spot price
- Battery state of charge profile
- CO2 intensity by hour

---

## Setup (Local)

```bash
# Clone or copy this folder, then:
pip install -r requirements.txt
streamlit run app.py
```

App opens at http://localhost:8501

---

## Deploy to Streamlit Cloud (Free)

1. Push this folder to a GitHub repo
2. Go to https://share.streamlit.io
3. Connect your GitHub account
4. Select repo → branch → `app.py`
5. Click Deploy — you get a public shareable link

---

## Data Sources

- ENTSO-E Transparency Platform (entso-e.eu/data/transparency-platform)
- Bundesnetzagentur SMARD (smard.de)
- Ember Climate (ember-climate.org)

Note: Current version uses realistic synthetic data modelled on these sources.
To wire in live data, use the SMARD API or ENTSO-E REST API with your API key.

---

## Tech Stack

- Python 3.11+
- Streamlit 1.32+
- Plotly 5.18+ (interactive charts)
- Pandas + NumPy (data processing)
