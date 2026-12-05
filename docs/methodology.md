# Methodology and specification reconciliation

## Reconstruction decisions

The source specification defines an Iowa district-year dataset for 1981–2016 with 2016 held out, seven durations and six heat sums, nine development stages, and four interactive panels. Original precomputed thermal-times tables were not supplied; the paper reports analysis for 1996–2016 and the specification requests 1981–2016. The application therefore does not claim exact original dataset replication.

Weekly percentages are public report estimates, not plant-level measurements. For each district or state, stage and year, use the earliest observed 50% crossing, interpolating logit percentages between bounding report dates (maximum 14 days), rounding to nearest day. Exact 50% is used directly; for a bracket with 0 or 100, use linear interpolation. No extrapolation. IEM's statewide plot source can append terminal 100% values; the pipeline removes terminal 100% rows conservatively before detecting crossings. Same-date identical values are deduplicated; conflicts invalidate the stage-year series. Nonmonotone series are logged; a first crossing remains the interpretation. Out-of-order stage rows are rejected and counted. All absent stage or thermal values remain absent. The IEM district ingestion currently lists seven corn stages; tasseling and milk are not guaranteed and may be completely missing. State series supports milk where reported, but not tasseling. State scope never stands in for district observations.

Use interval endpoints Planting→Harvest, Planting→Silking, Silking→Harvest, Silking→Dough, Dough→Dent, Dent→Maturity, and Maturity→Harvest. Duration = end date minus start date; sum daily heat for [start,end). This half-open choice ensures the five disjoint intervals sum to the season; the paper uses inclusive endpoints, so exact original totals can differ. Store absolute duration and accumulated heat (equivalent to multiplying full-season values by proportions when available). Historical date charts normalize to a 365-day calendar, while interval calculations use actual dates. The district grid is schematic rather than a Folium boundary map.

## Thermal calculations

All temperature units are °C. Daymet V4 representative grid points replace the paper's county-level planted-area weighted PRISM temperatures. Coordinates and raw-response checksums are included in provenance. The state uses a central Iowa point rather than a statewide area-weighted average, another approximation. Mean temperature is (Tmin+Tmax)/2.

- GDD(a,b) = max(0, (clip(Tmin,a,b)+clip(Tmax,a,b))/2 − a), for (10,30) and (8,34).
- KDD(a,b) = GDD(a,b) − max(Tmax−30,0) for both variants as described by Zai et al. Negative values are allowed.
- CHU = [1.8 max(Tmin−4.4,0) + max(0, 3.33 u − 0.084 u²)]/2, u=max(Tmax−10,0). Use the conventional CHU form rather than the apparent sign/decimal errors in Table 1 of Zai et al.
- GTI vegetative = 0.043177 Tmean² − 0.000894 Tmean³; reproductive = 5.3581 + 0.011178 Tmean². Use the reproductive equation from silking to harvest because the full-season definition extends beyond maturity.

Thermal totals require every daily value in the interval and a known silking date. Data missing at any daily date invalidate the interval heat sums (duration still retained). GDD, KDD, CHU and GTI are distinct scales. The donut uses only five disjoint subintervals; reproductive is an overlapping aggregate and would double-count heat if included as a sixth slice. The heat comparison table covers all indices; no literature recommendation is asserted to be the empirically best index for reconstructed data.

## Statistics and regression

Pool district-year rows equally within the geographic scope. Sample SD (n−1), CV = SD/mean × 100, linear-interpolated quantiles. Forecast is a pooled simple OLS D=a+bH. Fit using selected start through target year−1; require ten distinct complete training years. Forecast all target-year records, then refit for the next year. Never train or rank on 2016. Fit all prior years through 2015 for independent holdout. The predictor is the realised accumulated heat over the actual interval, so this is contemporaneous validation, not a planting-time prediction of yield or harvest date without future temperature knowledge. No leakage from 2016 duration into training, but the input is not available prospectively.

Metrics: MAE, RMSE, MAPE, normalized RMSE (100×RMSE/mean actual); paper score R²_CV = 1−MSE/mean(actual)²; conventional out-of-sample R² = 1−SSE/SST separately. Calibration slope and R² regress observed on predicted. Rankings use paper R²_CV. Undefined metrics are shown as missing. Literature labels use CHU for vegetative/R-1 and GTI otherwise. The specification's suggested excellent/good thresholds (MAPE <5%/<10%, paper R²_CV ≥0.95/≥0.80) are descriptive only, not independent validation.

## Calendar

Stage mean, median and 5th/95th quantiles over available rows. Selected-year stage value is an arithmetic average across districts or an individual district. Planting scenarios add historical median offsets to the candidate dates (defaults Apr 20, May 1, May 10). Supported input is month name + day or numeric MM-DD or MM/DD; invalid dates shown. High risk within Jul 25–Aug 10; moderate within three days outside; low otherwise. Hard rules: planting DOY>135, silking>206, silking-to-maturity<55 days, harvest>305. These are heuristic windows rather than measured yield loss.

## Remaining verification

Source export and live deployment need an internet-enabled run. Full district coverage, all nine stages, and numerical parity with the unavailable source CSVs are not established. The UI reports missing values instead of filling them. Unit tests validate algorithms on explicit test-only fixtures; no real-source accuracy metrics are claimed until acquisition. The website uses native SVG and JavaScript, no Shiny server or external chart library.
