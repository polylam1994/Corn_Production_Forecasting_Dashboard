# Iowa Corn Phenology & Thermal Forecasting

A browser-based agricultural analytics application for historical corn growth duration, thermal heat accumulation, planting scenarios and expanding-window out-of-sample regression. Designed for static hosting with no application server or paid API key.

**Deployment:** GitHub Pages via GitHub Actions. The intended address is https://polylam1994.github.io/Corn_Production_Forecasting_Dashboard/. Deployment and real-data coverage must be confirmed from the workflow.

## Features

- Data explorer: district selections, year range, seven interval definitions, summary statistics, percentile references, distributions, sortable tables.
- Heat-sum analytics: six thermal indices, annual mean and SD, OLS scatter, non-overlapping thermal shares, schematic spatial grid.
- Calendar: nine stage slots, historical envelope, selected-year comparison, governance windows, three planting scenarios, four heuristic risk flags.
- Forecasting: pooled expanding-window OLS, minimum ten distinct training years, independent 2016 holdout, six-index comparison, MAPE/RMSE/MAE/nRMSE and two R² definitions.
- Data and result downloads, reset, responsive design, missing-data error, actual coverage and source checksums.

## Data sources and scope

The original Thermaltimes-IA and Thermaltimes2016-IA CSVs were not available. The reconstruction uses public USDA-NASS crop progress from the Iowa Environmental Mesonet (district report export, and independent state series), plus NASA ORNL Daymet daily temperatures. Historical target is 1981–2016, nine districts and a separate Iowa state series; observed coverage is determined by the pipeline, not assumed. Missing observations are never invented. State data are never replicated as district values. Daymet representative points are not PRISM county-area-weighted temperatures. See [methodology](docs/methodology.md), [data dictionary](docs/data_dictionary.md) and [provenance](docs/provenance.md).

## Architecture

```mermaid
flowchart LR
 A[USDA-NASS / IEM weekly progress] --> C[Python ETL]
 B[ORNL Daymet daily temperature] --> C
 C --> D[Stage crossing and thermal accumulation]
 D --> E[Schema, duplicate and coverage validation]
 E --> F[JSON + provenance + tests]
 F --> G[GitHub Actions / Pages]
 G --> H[Browser JavaScript analytics and CSV exports]
```

## Run locally

```bash
python -m venv .venv
# Activate the environment using your OS shell.
pip install -r requirements.txt
python scripts/build_data.py
python -m http.server 8000 --directory site
```

Open http://localhost:8000. Internet access is required for the initial build only; analytical computations use the static JSON after publication. If source acquisition or schema validation fails, no fictional fallback is provided.

## Tests

```bash
python -m unittest discover -s tests -v
node --test tests/model.test.cjs
pip install -r requirements-dev.txt
python -m playwright install chromium
python tests/browser_smoke.py
```

A separate fixture smoke mode injects mathematical test values only in an isolated test browser. It never writes synthetic rows to site/data.json. The live workflow uses real data only. Local unit tests passed (11 Python and 8 Node tests); this environment blocked browser navigation and external downloads. Real-source and live browser verification remain pending.

## Deploy

1. Under Settings → Pages, set Build and deployment → Source to GitHub Actions.
2. Open Actions → Validate data and publish dashboard → Run workflow. It will also run when source files change.
3. Review workflow logs. Build creates site/data.json, site/provenance.json and a screenshot from the actual data. It uploads the site to GitHub Pages, deploys it, then checks the served JSON checksum and asset HTTP responses.
4. A failed acquisition, validation, or browser test prevents a new deployment. Existing successful Pages deployments remain untouched. Fixed historical data are cached on success; there is no recurring download schedule. Use manual refresh for source revisions.

## Licence and citations

Source code: MIT. Data retain upstream terms; cite USDA NASS, Iowa Environmental Mesonet, and ORNL Daymet. The original specification and source paper are not redistributed. See [third-party attribution](docs/provenance.md).

Research reference: Zai, F. H., Hamers, H., & McSharry, P. E. (2019). Evaluating the Predictive Accuracy of Corn Phenological Durations in Iowa and Illinois. Agronomy Journal, 111, 1128–1140. https://doi.org/10.2134/agronj2018.04.0294.
