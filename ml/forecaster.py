# Import pandas for data manipulation, numpy for numerical operations, and sklearn for ML models
import pandas as pd, numpy as np
from datetime import timedelta
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler
import warnings; warnings.filterwarnings('ignore')

# Forecast using Facebook Prophet with yearly and weekly seasonality
def forecast_prophet(daily_df, periods=6):
    try:
        from prophet import Prophet
    except ImportError:
        return pd.DataFrame()  # Return empty if Prophet is not installed

    # Aggregate daily costs and prepare data in Prophet's required format (ds = date, y = value)
    train = daily_df.groupby("date")["cost"].sum().reset_index()
    train.columns = ["ds", "y"]
    train["ds"] = pd.to_datetime(train["ds"])

    # Fit Prophet model with yearly/weekly seasonality and conservative prior scales
    m = Prophet(yearly_seasonality=True, weekly_seasonality=True, daily_seasonality=False,
                seasonality_prior_scale=0.1, changepoint_prior_scale=0.05).fit(train)

    # Generate future dates for the specified number of months (periods * 30 days)
    fc = m.predict(m.make_future_dataframe(periods=periods * 30))
    fc = fc[fc["ds"] > train["ds"].max()].copy()  # Keep only future predictions
    fc["month"] = fc["ds"].dt.to_period("M").astype(str)

    # Aggregate predictions by month and return as a clean DataFrame
    return fc.groupby("month")["yhat"].sum().reset_index().rename(
        columns={"yhat": "predicted_cost"}
    ).round(2)

# Forecast using XGBoost regressor with engineered date features
def forecast_xgboost(daily_df, periods=6):
    try:
        import xgboost as xgb
    except ImportError:
        return pd.DataFrame()  # Return empty if XGBoost is not installed

    # Aggregate daily costs and create date-based feature columns
    daily = daily_df.groupby("date")["cost"].sum().reset_index().sort_values("date")
    daily.columns = ["date", "cost"]
    for c in ["year", "month", "day", "dayofweek", "quarter", "dayofyear"]:
        daily[c] = getattr(daily["date"].dt, c)
    daily["days_since"] = (daily["date"] - daily["date"].min()).dt.days

    # Define feature set and train XGBoost regressor
    feat = ["year", "month", "day", "dayofweek", "quarter", "dayofyear", "days_since"]
    X, y = daily[feat].values, daily["cost"].values
    model = xgb.XGBRegressor(n_estimators=200, max_depth=6, learning_rate=0.1,
                              random_state=42, verbosity=0).fit(X, y)

    # Generate future dates and compute the same features for prediction
    fut = pd.DataFrame({
        "date": [daily["date"].max() + timedelta(days=i) for i in range(1, periods * 30 + 1)]
    })
    for c in feat:
        if c != "days_since":
            fut[c] = getattr(fut["date"].dt, c)
        else:
            fut[c] = (fut["date"] - daily["date"].min()).dt.days

    # Predict and aggregate by month
    fut["predicted_cost"] = model.predict(fut[feat].values)
    fut["month"] = fut["date"].dt.to_period("M").astype(str)
    return fut.groupby("month")["predicted_cost"].sum().reset_index().round(2)

# Forecast using simple Linear Regression with days_since, month, and quarter features
def forecast_linear(daily_df, periods=6):
    # Aggregate daily costs and create feature columns
    daily = daily_df.groupby("date")["cost"].sum().reset_index().sort_values("date")
    daily.columns = ["date", "cost"]
    daily["days_since"] = (daily["date"] - daily["date"].min()).dt.days
    daily["month"] = daily["date"].dt.month
    daily["quarter"] = daily["date"].dt.quarter

    # Train linear regression model
    model = LinearRegression().fit(
        daily[["days_since", "month", "quarter"]].values, daily["cost"].values
    )

    # Generate future dates and predict
    fut = pd.DataFrame({
        "date": [daily["date"].max() + timedelta(days=i) for i in range(1, periods * 30 + 1)]
    })
    fut["days_since"] = (fut["date"] - daily["date"].min()).dt.days
    fut["month"] = fut["date"].dt.month
    fut["quarter"] = fut["date"].dt.quarter
    fut["predicted_cost"] = model.predict(fut[["days_since", "month", "quarter"]].values)
    fut["month"] = fut["date"].dt.to_period("M").astype(str)
    return fut.groupby("month")["predicted_cost"].sum().reset_index().round(2)

# Alias for XGBoost forecast (backward compatibility)
def forecast_monthly_costs_xgb(daily_df, periods=6):
    return forecast_xgboost(daily_df, periods)

# Ensemble forecast: average predictions from Prophet, XGBoost, and Linear Regression
def ensemble_forecast(daily_df, periods=6):
    forecasts = []
    # Collect non-empty forecasts from all three methods
    for fn in [forecast_prophet, forecast_xgboost, forecast_linear]:
        f = fn(daily_df, periods)
        if not f.empty:
            forecasts.append(f.set_index("month")["predicted_cost"])

    # Fall back to linear regression if all other methods fail
    if not forecasts:
        return forecast_linear(daily_df, periods)

    # Average all forecasts together
    return pd.concat(forecasts, axis=1).mean(axis=1).round(2).reset_index().rename(
        columns={0: "predicted_cost", "index": "month"}
    )

# Fast forecast using linear regression (used as the default by CostAnalyzer)
def fast_forecast(daily_df, periods=6):
    return forecast_linear(daily_df, periods)