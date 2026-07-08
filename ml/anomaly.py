# Import pandas for data manipulation, numpy for numerical operations, sklearn for ML models
import pandas as pd, numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
import warnings; warnings.filterwarnings('ignore')

# Detect cost anomalies using Isolation Forest algorithm
def detect_iforest(daily_df, contamination=0.05):
    if daily_df is None:
        return pd.DataFrame()
    # Aggregate daily costs into features: total cost, number of services, avg cost, max cost
    agg = daily_df.groupby("date").agg(
        total_cost=("cost", "sum"),
        num_services=("service", "nunique"),
        avg_cost=("cost", "mean"),
        max_cost=("cost", "max")
    ).fillna(0)

    # Standardize features and apply Isolation Forest to flag anomalies (-1 = anomaly)
    X = StandardScaler().fit_transform(
        agg[["total_cost", "num_services", "avg_cost", "max_cost"]].values
    )
    agg["is_anomaly"] = IsolationForest(
        contamination=contamination, random_state=42
    ).fit_predict(X) == -1

    # Calculate expected cost, deviation, and percentage deviation from mean
    mean = agg["total_cost"].mean()
    agg["expected_cost"] = mean
    agg["deviation"] = agg["total_cost"] - mean
    agg["deviation_pct"] = (agg["deviation"] / mean) * 100
    return agg.reset_index()

# Detect anomalies using XGBoost regression error thresholding
def detect_xgb_anomaly(daily_df, contamination=0.05):
    try:
        import xgboost as xgb
    except ImportError:
        return pd.DataFrame()  # Return empty if XGBoost is not installed
    if daily_df is None:
        return pd.DataFrame()

    # Aggregate daily costs and add date-based features
    agg = daily_df.groupby("date").agg(
        total_cost=("cost", "sum"),
        num_services=("service", "nunique"),
        avg_cost=("cost", "mean"),
        max_cost=("cost", "max")
    ).fillna(0).reset_index()
    for c in ["year", "month", "day", "dayofweek"]:
        agg[c] = getattr(agg["date"].dt, c)

    # Train XGBoost regressor to predict total_cost and measure prediction error
    feat = ["year", "month", "day", "dayofweek", "total_cost", "num_services", "avg_cost", "max_cost"]
    model = xgb.XGBRegressor(n_estimators=100, max_depth=4, learning_rate=0.1,
                              random_state=42, verbosity=0).fit(agg[feat].values, agg["total_cost"].values)
    agg["predicted"] = model.predict(agg[feat].values)
    agg["error"] = np.abs(agg["total_cost"] - agg["predicted"])

    # Flag anomalies as dates where prediction error exceeds the contamination threshold percentile
    agg["is_anomaly"] = agg["error"] > np.percentile(agg["error"], (1 - contamination) * 100)
    mean = agg["total_cost"].mean()
    agg["expected_cost"] = mean
    agg["deviation"] = agg["total_cost"] - mean
    agg["deviation_pct"] = (agg["deviation"] / mean) * 100
    return agg[["date", "total_cost", "expected_cost", "deviation", "deviation_pct", "is_anomaly"]]

# Detect anomalies using a TensorFlow/Keras autoencoder (reconstruction error method)
def detect_autoencoder(daily_df, contamination=0.05):
    try:
        import tensorflow as tf
        from tensorflow import keras
        from tensorflow.keras import layers
    except ImportError:
        return pd.DataFrame()  # Return empty if TensorFlow is not installed
    if daily_df is None:
        return pd.DataFrame()

    # Aggregate daily costs into features
    agg = daily_df.groupby("date").agg(
        total_cost=("cost", "sum"),
        num_services=("service", "nunique"),
        avg_cost=("cost", "mean"),
        max_cost=("cost", "max")
    ).fillna(0)

    # Standardize features
    X = StandardScaler().fit_transform(
        agg[["total_cost", "num_services", "avg_cost", "max_cost"]].values
    )

    # Build and train a simple autoencoder (4 -> 3 -> 4 architecture)
    inp = layers.Input(shape=(X.shape[1],))
    encoded = layers.Dense(3, activation="relu")(inp)
    decoded = layers.Dense(X.shape[1], activation="linear")(encoded)
    ae = keras.Model(inp, decoded)
    ae.compile(optimizer="adam", loss="mse")
    ae.fit(X, X, epochs=20, batch_size=16, verbose=0, shuffle=False)

    # Flag anomalies based on reconstruction error threshold
    mse = np.mean((X - ae.predict(X, verbose=0)) ** 2, axis=1)
    agg["is_anomaly"] = mse > np.percentile(mse, (1 - contamination) * 100)

    # Calculate expected cost, deviation, and percentage deviation
    mean = agg["total_cost"].mean()
    agg["expected_cost"] = mean
    agg["deviation"] = agg["total_cost"] - mean
    agg["deviation_pct"] = (agg["deviation"] / mean) * 100
    return agg.reset_index()

# Alias for Isolation Forest anomaly detection (backward compatibility)
def detect_anomalies_isolation_forest(daily_df, contamination=0.05):
    return detect_iforest(daily_df, contamination)

# Ensemble anomaly detection: combine Isolation Forest, XGBoost, and Autoencoder via majority voting
def ensemble_anomaly(daily_df, contamination=0.05):
    results = []
    # Collect anomaly flags from all three methods
    for fn in [detect_iforest, detect_xgb_anomaly, detect_autoencoder]:
        r = fn(daily_df, contamination)
        if not r.empty:
            results.append(r.set_index("date")["is_anomaly"])

    # Fall back to Isolation Forest if no other methods succeeded
    if not results:
        return detect_iforest(daily_df, contamination)

    # Majority voting: an anomaly is flagged if at least half+1 of methods agree
    vote = pd.concat(results, axis=1).sum(axis=1)
    base = detect_iforest(daily_df, contamination)
    base["is_anomaly"] = (vote >= (len(results) // 2 + 1)).values
    return base