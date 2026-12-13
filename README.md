# Florida Flood Claims Forecasting

Forecasting monthly flood insurance claim counts for Florida with Python, SQL and PostgreSQL.

## Objective
- When do flood claims peak?
- Which months had the most claims?
- Can a time series model beat a simple baseline?

## Data
[OpenFEMA NFIP Redacted Claims, version 3](https://www.fema.gov/openfema-data-page/nfip-redacted-claims-v3), filtered to Florida losses from 2000 (317,752 claims). The data file is not included because of its size.

## Method
1. Read the Parquet file with PyArrow.
2. Bulk-load into PostgreSQL with `COPY`.
3. Build a monthly view (`sql/v_monthly.sql`), excluding recent incomplete months. Results use data up to May 2026.
4. Explore seasonality and stationarity.
5. Compare models on a 24-month holdout, using log(1 + count).
6. Forecast 19 months with SARIMA(1,0,1)(0,1,1,12).

## Results
| Model | MAE | RMSE |
|---|---|---|
| Seasonal naive | 3,722.8 | 12,145.3 |
| SARIMA | 3,344.4 | 11,994.6 |
| Exponential smoothing | 3,343.6 | 11,994.4 |

## Findings
- September has the highest average claims.
- The largest month is September 2024, with 55,082 claims.
- Both models improve MAE by about 10% over the baseline, but RMSE by only about 1%.

![Monthly claims](images/monthly_claims.png)
![Average by calendar month](images/calendar_month.png)
![Decomposition](images/decomposition.png)

## Limitations
- NFIP claims for one state only.
- The models cannot predict individual hurricanes.
- The forecast is a typical-month baseline (about 1,835 claims for 2027), not an expected total.
- A single holdout period was used, and model orders were not optimised.

## How to run
1. Install the libraries: `pip install -r requirements.txt`
2. Download the Parquet file to the project folder and create a database: `CREATE DATABASE flood;`
3. In the notebook, set `FILE` to your file path and run it up to the loading step.
4. Run `sql/v_monthly.sql` in the `flood` database.
5. Run the rest of the notebook. To rerun only the forecast, set `DB_URL` and run `python forecast.py`.
