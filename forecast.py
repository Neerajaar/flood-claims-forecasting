"""Backtest models, forecast monthly flood claims and write an alert summary."""
import os

import numpy as np
import pandas as pd
from sqlalchemy import create_engine
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from statsmodels.tsa.statespace.sarimax import SARIMAX

engine = create_engine(os.environ["DB_URL"])


def sarima(series):
    return SARIMAX(series, order=(1, 0, 1),
                   seasonal_order=(0, 1, 1, 12)).fit(disp=False)


# 1. Monthly series
s = (pd.read_sql("SELECT month, claim_count FROM v_monthly ORDER BY month",
                 engine, parse_dates=["month"])
       .set_index("month")["claim_count"].asfreq("MS"))
y = np.log1p(s)

# 2. Backtest on the last 24 months
train, test = y[:-24], y[-24:]
preds = {
    "Seasonal naive": np.tile(train[-12:].values, 2),
    "SARIMA": sarima(train).forecast(24).values,
    "Exponential smoothing": ExponentialSmoothing(
        train, seasonal="add", seasonal_periods=12).fit().forecast(24).values,
}
actual = np.expm1(test.values)
for name, p in preds.items():
    error = actual - np.expm1(p)
    print(name, "MAE:", round(np.abs(error).mean(), 1),
          "RMSE:", round(np.sqrt((error ** 2).mean()), 1))

# 3. Forecast 19 months ahead with SARIMA
result = sarima(y).get_forecast(steps=19)
ci = result.conf_int(alpha=0.2)  # 80% interval
out = pd.DataFrame({
    "month": result.predicted_mean.index,
    "forecast": np.expm1(result.predicted_mean.values),
    "lower": np.expm1(ci.iloc[:, 0].values),
    "upper": np.expm1(ci.iloc[:, 1].values),
})
cols = ["forecast", "lower", "upper"]
out[cols] = out[cols].clip(lower=0)
out.to_sql("forecast", engine, index=False, if_exists="replace")

# 4. Was the latest usable month unusually high?
check = sarima(y[:-1]).get_forecast(steps=1)
limit = np.expm1(check.conf_int(alpha=0.2).iloc[0, 1])
summary = pd.DataFrame([{
    "month": s.index[-1].strftime("%Y-%m"),
    "actual": int(s.iloc[-1]),
    "upper_limit": round(float(limit)),
    "alert": "YES" if s.iloc[-1] > limit else "NO",
}])
path = os.environ.get("SUMMARY_PATH", "summary.csv")
summary.to_csv(path, index=False)
print("Forecast saved. Summary written to", path)
