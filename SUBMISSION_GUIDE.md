# Submission guide

## 1. Run it in VS Code
1. Unzip, then in VS Code use File > Open Folder and choose `uk-top50-analysis`.
2. Open Terminal > New Terminal and follow "Run the dashboard" in README.md.
3. On Windows, if activation is blocked, skip it: every command in the README also works without it.

## 2. Put it on GitHub
1. Create a new empty public repository named `uk-top50-analysis`.
2. In the VS Code terminal (replace YOUR_USERNAME):
```bash
git init
git add .
git commit -m "UK Top 50 market structure analysis"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/uk-top50-analysis.git
git push -u origin main
```
Check that the data may be shared publicly under your internship rules before making the repository public.

## 3. Deploy the dashboard
1. Sign in at share.streamlit.io with GitHub.
2. Create app, pick the repository, branch `main`, main file `app.py`, then Deploy.
3. Open the link in a private window to confirm it loads, and use that link in the form.

## 4. Project video script (about 3 minutes)
1. Problem: UK strategy should not be copied from other markets.
2. Data: 555 daily Top 50 snapshots; duplicates removed; collaborations split; nationality added by hand.
3. Dashboard: show the KPI cards, then change the date range, artist, solo/collaboration and album type filters.
4. Finding 1: 30.9% of entries feature a UK artist, and this fell year on year for June to November.
5. Finding 2: UK songs still appear at a similar rate but their chart runs got shorter.
6. Finding 3: explicit tracks and singles are more common in the Top 10.
7. Recommendation: invest in keeping UK songs on the chart, lead with singles, pick collaborators for fit.
8. Limits: one playlist, no stream counts, associations only.

Record the internship feedback video separately, in your own words.

## Before you submit
- Add your name: `python scripts/build_reports.py --author "Your Name"`, then save both Word files as PDF.
- Read the research paper once, so you can explain every number in it.
