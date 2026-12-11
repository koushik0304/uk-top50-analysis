# UK Top 50 Playlist: Market Structure, Artist Diversity and Content Localisation

Analysis of daily UK Top 50 playlist snapshots (18 May 2024 to 27 November 2025) for Atlantic Recording Corporation.

## Run the dashboard

Needs Python 3.11 or newer.

```bash
python -m venv .venv
# Windows:      .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

## Tests and reports

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
python scripts/build_reports.py --author "Your Name"
```

The script writes Word files; use "Save as PDF" in Word to refresh the PDFs.

## Structure

| Path | Contents |
|---|---|
| `app.py` | Streamlit dashboard |
| `src/analysis.py` | Cleaning and metrics |
| `data/` | Playlist data and artist nationality lookup |
| `reports/` | Research paper, executive summary, figures |
| `scripts/` | Report and lookup builders |
| `tests/` | Automated tests |

## Key results

- Top 5 artists hold 15.3% of artist credits; 356 artists in total.
- 30.9% of entries feature a UK artist (41.8% to 23.8%, June to November 2024 vs 2025).
- 17.7% of entries are collaborations; 32.0% are explicit.
- Singles are 39.7% of entries but 54.0% of the Top 10.

## Assumptions

- Nationality is compiled by hand and is not part of the source data. Edit `data/artist_countries.csv` to correct it
  (running `scripts/make_countries.py` overwrites your edits).
- Where one date had two snapshots, the first is kept.
- The Content Variety Index is defined for this project (see the research paper, section 3).
