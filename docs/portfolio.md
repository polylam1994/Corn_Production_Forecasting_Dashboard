# Portfolio preparation

**Title:** Iowa Corn Phenology & Thermal Forecasting — Agricultural Data Science Dashboard

**Project description:** An agricultural analytics application for exploring Iowa corn development, comparing six thermal indices, simulating planting scenarios and evaluating expanding-window linear regression with a separate 2016 validation year. Designed for reproducible historical-data acquisition and static deployment.

**Featured section (after successful deployment):** Explore historical corn phenology, thermal heat accumulation and out-of-sample duration modelling in an interactive dashboard. Includes source provenance and a documented reconstruction methodology.

**LinkedIn draft (publish only after confirming real data and deployment):**

I have developed an agricultural data science project focused on Iowa corn phenology and thermal-duration modelling. The dashboard combines an automated Python data pipeline, interactive JavaScript visualisations, six thermal-index comparisons and expanding-window regression with a separate 2016 holdout.

The project emphasises reproducibility, data quality, transparent assumptions and honest model evaluation. The original thermal-times tables were unavailable, so the reconstruction explicitly distinguishes USDA crop-progress observations from Daymet gridded temperature estimates and keeps statewide and district records separate.

Once deployment is confirmed, add the live dashboard URL, actual observed coverage, and independently verified evaluation metrics from the deployed site.

**CV project description:** Developed a static agricultural analytics dashboard with Python ETL, six thermal-index calculations, interactive historical analysis, planting-date scenario modelling and time-aware regression validation.

- Implemented expanding-window OLS with a ten-year minimum training window and isolated 2016 holdout, including multiple regression evaluation metrics.
- Developed a reproducible data-processing pipeline incorporating source checksums, schema validation, duplicate handling and explicit missing-data rules.
- Built a responsive JavaScript dashboard and GitHub Actions deployment workflow; passed 19 local Python and JavaScript unit tests. End-to-end source acquisition, browser and deployment checks pending.

**Technical skills:** Python, pandas, ETL, data provenance, quality validation, time-series cross-validation, linear regression, feature engineering, data visualization, JavaScript, HTML/CSS, GitHub Actions, automated testing.

## Interview prompts

1. Why expanding-window rather than random CV? It ensures every target year is predicted using only earlier years and better matches temporal evaluation.
2. Why hold out 2016? It provides a separate final-year check independent of ranking on rolling CV.
3. How do you handle missing progress percentages? Only use an observed 50% bracket; no extrapolation or fabricated dates. Conflicting duplicates invalidate the series and missing heat days invalidate that heat sum.
4. Does this predict yields at planting? No. It models growth duration conditional on accumulated heat over the realised interval, not yield or a true ex-ante prediction.
5. Why use Daymet? Its documented point API avoids an enormous PRISM download and requires no paid key; it is an explicit reconstruction approximation rather than planted-area-weighted PRISM data.
6. How is a bad build prevented from replacing the live site? Validate the dataset and run model/browser tests before uploading the Pages artifact; compare the deployed JSON checksum with the build output.
