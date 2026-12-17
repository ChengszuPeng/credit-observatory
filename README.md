# Credit Observatory

**[Open the browser research brief](https://chengszupeng.github.io/credit-observatory/)** · 16 December 2026 snapshot · No installation or login required.

The Moody’s Baa–Aaa gap rose 1 bp over the final 60 joint observations before the March 2000 Nasdaq peak and fell 9 bp before the October 2007 S&P 500 peak. It rose 7 bp in the equivalent window ending December 16, 2026. The brief also compares five technology issuers’ [reported CDS trades](https://www.thecapex.report/credit) for December 15, including some converted spreads. There is no continuous CDS history or verified current CDX IG/HY feed here.

The public brief is a fixed snapshot. The seven-page Streamlit dashboard runs locally and supports licensed CSV imports. Restricted datasets, credentials and generated local reports are excluded from Git.

A local US corporate credit research terminal. Start with **Market Overview**, check **Data Quality and Sources**, then open **Quantitative Research** to audit the evidence. The standalone report is generated at `reports/credit-review.html`. It contains a dated snapshot, a historical exhibit, source links, performance diagnostics and issuer case studies.

## Run locally

On the prepared Mac, double-click **Open Credit Observatory.command** in Finder. Keep its Terminal window open. The launcher opens the browser after the server responds. Press Control-C in that window to stop it. Double-click the launcher again after restarting your Mac.

Use Python 3.12 and run commands from the repository root. For a new checkout on macOS or Linux use the following commands.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
python update.py
python -m pytest -q
python -m streamlit run app.py --server.port 8517
```

For subsequent sessions, activate the environment and run the last command. Visit [localhost](http://127.0.0.1:8517). The server binds to loopback. Keep it private. The lock captures the tested environment. The shorter requirements.txt lists direct dependencies. The test harness uses two relative symlinks for Streamlit's file-relative page resolver and requires symlink support.

| Operation | Command |
|---|---|
| Rebuild offline from raw cache | `python update.py --offline` |
| Download and rebuild once | `python update.py` |
| Automatic polling while the process runs | `python update.py --every-hours 12` |
| Inspect checks and failures | `tail -50 pipeline.log` |
| Check code | `ruff check app.py pages src update.py` |

Only run one updater at a time. Stop a polling process with Ctrl+C. Refresh the dashboard tab after an update. No system scheduler or external hosting is configured. Restart Streamlit after changing config.yaml. CSV exports are generated locally. Do not publish vendor data, the local database or the generated report without applicable permissions.

## Data lineage

- **src/data/fetch.py** downloads 17 FRED CSVs and the [Federal Reserve EBP file](https://www.federalreserve.gov/econres/notes/feds-notes/ebp_csv.csv). A one-hour cache, four workers, three attempts, schema checks and replacement after validation protect the local files. A failed request leaves prior observations in place. Check logs and stale flags. No FRED key is required for these graph downloads.
- **src/data/store.py** validates observations and writes SQLite tables `market` and `catalog` in data/processed/market.db plus matching Parquet files. Inspect catalog for actual dates, units, file modification times in UTC, SHA-256, gaps, restrictions and provider links. Retrieval time assumes cached files retain their download timestamp. Blank counts exclude dates the provider omitted entirely. Public data are latest-vintage snapshots, overwritten on refresh. Archive permitted snapshots before refreshing for exact replication.
- OAS and EBP are multiplied by 100 to convert percentage points to bp. Baa–Aaa, Baa minus the 10-year Treasury and 10Y minus 2Y use same-date yield differences times 100. Yields are in percent. VIX is quoted in index points. NFCI and adjusted NFCI are standardized index levels. BCNSDODNS tracks nonfinancial corporate debt securities and loans in USD millions. DRBLACBS measures delinquencies on commercial and industrial bank loans. No issuer default rate was verified.
- [ICE HY notes](https://fred.stlouisfed.org/series/BAMLH0A0HYM2) describe a three-year limit from April 2026 and restrictions on reproduction. At initial retrieval ICE history started December 2023 and S&P 500 started December 2016. For older periods use [Moody’s Baa](https://fred.stlouisfed.org/series/DBAA) minus [Aaa](https://fred.stlouisfed.org/series/DAAA), [Nasdaq Composite](https://fred.stlouisfed.org/series/NASDAQCOM) and [Fed EBP research](https://www.federalreserve.gov/econres/notes/feds-notes/updating-the-recession-risk-and-the-excess-bond-premium-20161006.html). These measure distinct concepts. Obtain extended OAS from ICE under license for a like-for-like study. Cboe VIX is sourced through FRED. No Yahoo scraping is required.
- The catalog summarizes provider notes for research use. ICE, S&P, Nasdaq, Moody’s, Cboe and Chicago Fed retain applicable rights. Read each linked page and [FRED terms](https://fred.stlouisfed.org/legal/) before reuse. API access does not convey redistribution rights. Raw files, local results, HTML report, private quotes and secrets are ignored by Git.
- **data/filings.csv** is a curated annual dataset, updated manually from linked Microsoft reports and Meta's 10-K. SEC Companyfacts returned HTTP 403 during preparation. Add audited fiscal-year rows in USD millions and update the dated discussion in src/report.py if expanding the study. Missing FY2000 fields were not transcribed. Cash capex omits noncash additions and does not isolate AI projects. FCF equals CFO less cash capex. Debt excludes short-term borrowing and operating leases. Coverage uses operating profit divided by positive interest expense. Selected surviving companies are case studies only.

## Licensed derivatives

Use the CDS Monitor uploader or put a full history at data/raw/cds.csv then rebuild offline. A replacement supersedes the previous private file. Export a backup first. The exact header is `date,instrument,bps`. Use ISO dates, one nonnegative finite par spread per instrument per date, symbols CDX_IG, CDX_HY or CDS_TICKER_5Y. Supply a consistent currency, seniority, restructuring clause and close convention. Document index rolls and vendor attribution separately. Price quotes and upfront points require conversion by the data provider. The parser validates form, not authenticity. No synthetic quotes are bundled.

For an authorized CSV endpoint, copy .env.example to .env and set CDS_URL to an HTTPS URL and CDS_TOKEN to a bearer token. The GET request expects the same complete CSV, rejects redirects and keeps previous data on failure. Never embed credentials in URLs. An adapter is required for vendor-specific protocols. Only CDX IG enters the score to avoid overweighting issuers and mixing high-yield quoting conventions. No CDS timing inference is possible without licensed history.

## Scoring and validation

Weights and reference dates live in config.yaml. Weights express economic judgment and are not optimized on outcomes.

| Component | Default weight | Reason |
|---|---:|---|
| Baa–Aaa | 22 | Long-run lower-quality premium |
| HY and IG | 12 + 10 | Speculative and broad corporate funding pressure |
| CDX IG | 8 | Liquid protection pricing when licensed |
| Baa–Aaa 20-observation momentum | 14 | Deterioration before extreme levels |
| EBP | 8 | Compensation beyond modeled expected losses |
| Negative 10Y–2Y | 7 | Inversion and restrictive conditions |
| VIX | 9 | Equity option stress |
| Divergence | 5 | Widening while equities hold up |
| NFCI | 5 | Broader financing constraints |

Each continuous input is ranked against its own expanding history including the current observation, using average ranks for ties. Require 252 daily observations, 52 weekly NFCI or 24 monthly EBP. Divergence scores 100 if the gap rises at least 10 bp over 20 observed changes while Nasdaq is flat or higher over 20 sessions, otherwise zero. The core requires all five long-history components. Monitor requires at least half of configured weight and a quality gap. Available weights rescale to 100. Core is more comparable across time. Cutoffs are inclusive at the upper edge of 25, 50, 75 and 100. A high score is a relative stress reading. It has no probability interpretation.

The Nasdaq calendar sets the research clock. Spread features use joint valid observations. Bond holidays can extend a momentum window. The curve can carry four calendar days. NFCI and EBP enter after 7 and 50 calendar days from their date labels and expire 12 and 42 days after those buffers. These are conservative approximations, not vintage reconstruction. Z-scores use 60, 252 and 756 observations. Five-day velocity and its five-day slope measure acceleration. Correlations pair changes with returns, never price levels. Positive lag means later equity returns. PCA standardizes full-sample OAS changes for description only.

The prediction target is any close at least 8% below origin during the next 21 sessions. Sample every 21 sessions from 1991, before dropping incomplete rows. All features are lagged one session. Fit annually using only outcomes completed before the first test date. The model set includes expanding prevalence, drawdown plus VIX logistic regression, a credit-augmented logistic regression and a shallow decision tree. Compare ROC AUC, average precision, Brier loss and actual false positives. The report uses Core >50 for the binary alert even if display thresholds are edited. Recent monitor results begin after HY warm-up. Small samples, revisions, test-window phase and repeated crisis observations limit inference. The event anchors are retrospective and were never training labels. For a deployable study acquire point-in-time vintages, independent defaults, matched index histories and timestamped CDS, then reserve a fresh holdout.

The generated signals.parquet and predictions.csv live in data/processed. The prediction file includes the last training outcome date for each forecast. Tests cover validation, units of momentum, boundary behavior, causality under truncation, label alignment, fold separation and all seven pages. Integration tests require a populated cache. All results are for research use.
