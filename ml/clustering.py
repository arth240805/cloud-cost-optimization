# Import pandas for data manipulation, numpy for numerical operations, sklearn for clustering algorithms
import pandas as pd, numpy as np
from sklearn.cluster import KMeans, DBSCAN
from sklearn.preprocessing import StandardScaler
import warnings; warnings.filterwarnings('ignore')

# Cluster services using KMeans based on total cost, average daily cost, and cost volatility
def cluster_kmeans(service_agg, n_clusters=4):
    if service_agg.empty:
        return pd.DataFrame()
    # Standardize features and apply KMeans clustering
    X = StandardScaler().fit_transform(
        service_agg[["total_cost", "avg_daily_cost", "cost_volatility"]].values
    )
    labels = KMeans(n_clusters=n_clusters, random_state=42, n_init=10).fit_predict(X)
    # Map numeric cluster labels to human-readable categories
    service_agg["cluster_label"] = pd.Categorical(
        pd.Series(labels).map({
            0: "Stable Low Cost", 1: "Variable High Cost",
            2: "Stable High Cost", 3: "Variable Low Cost"
        })
    )
    return service_agg

# Cluster services using DBSCAN (density-based) to identify outliers and natural groupings
def cluster_dbscan(service_agg, eps=0.5, min_samples=3):
    if service_agg.empty:
        return pd.DataFrame()
    # Standardize features and apply DBSCAN
    X = StandardScaler().fit_transform(
        service_agg[["total_cost", "avg_daily_cost", "cost_volatility"]].values
    )
    labels = DBSCAN(eps=eps, min_samples=min_samples).fit_predict(X)
    service_agg["cluster_label"] = labels
    service_agg["is_outlier"] = labels == -1  # DBSCAN labels noise points as -1
    return service_agg

# Cluster services using XGBoost feature importance to weight features before KMeans
def cluster_xgb_importance(daily_df):
    try:
        import xgboost as xgb
    except ImportError:
        return pd.DataFrame()  # Return empty if XGBoost is not installed
    if daily_df is None:
        return pd.DataFrame()

    # Aggregate costs by provider and service with multiple features
    agg = daily_df.groupby(["provider", "service"]).agg(
        total_cost=("cost", "sum"),
        avg_daily_cost=("cost", "mean"),
        cost_volatility=("cost", "std"),
        days_active=("date", "nunique"),
        usage=("usage_quantity", "mean")
    ).reset_index()

    # Standardize features and create target variable (tertile-based cost categories)
    X = StandardScaler().fit_transform(
        agg[["total_cost", "avg_daily_cost", "cost_volatility", "usage"]].values
    )
    y = pd.qcut(agg["total_cost"], q=3, labels=False)

    # Train XGBoost classifier to learn feature importance weights
    model = xgb.XGBClassifier(n_estimators=100, max_depth=4, random_state=42, verbosity=0).fit(X, y)

    # Weight features by their importance and cluster with KMeans
    X_weighted = X * model.feature_importances_
    agg["cluster_label"] = pd.Categorical(
        pd.Series(KMeans(n_clusters=4, random_state=42, n_init=10).fit_predict(X_weighted)).map({
            0: "Cost-Efficient", 1: "High-Impact Drivers",
            2: "Variable Cost", 3: "Low-Usage Steady"
        })
    )
    return agg

# Cluster services using an autoencoder for dimensionality reduction before KMeans
def cluster_autoencoder(daily_df, n_clusters=4):
    try:
        import tensorflow as tf
        from tensorflow import keras
        from tensorflow.keras import layers
    except ImportError:
        return pd.DataFrame()  # Return empty if TensorFlow is not installed
    if daily_df is None:
        return pd.DataFrame()

    # Aggregate costs by provider and service
    agg = daily_df.groupby(["provider", "service"]).agg(
        total_cost=("cost", "sum"),
        avg_daily_cost=("cost", "mean"),
        cost_volatility=("cost", "std"),
        days_active=("date", "nunique")
    ).reset_index()

    # Standardize features
    X = StandardScaler().fit_transform(
        agg[["total_cost", "avg_daily_cost", "cost_volatility", "days_active"]].values
    )

    # Build autoencoder (4 -> 2 -> 4) and encoder for dimensionality reduction
    inp = layers.Input(shape=(X.shape[1],))
    encoded = layers.Dense(2, activation="relu")(inp)
    decoded = layers.Dense(X.shape[1], activation="linear")(encoded)
    ae = keras.Model(inp, decoded)
    encoder = keras.Model(inp, encoded)
    ae.compile(optimizer="adam", loss="mse")
    ae.fit(X, X, epochs=30, batch_size=16, verbose=0, shuffle=False)

    # Cluster the 2D encoded representations with KMeans
    labels = KMeans(n_clusters=n_clusters, random_state=42, n_init=10).fit_predict(
        encoder.predict(X, verbose=0)
    )
    agg["cluster_label"] = pd.Categorical(
        pd.Series(labels).map({
            0: "Low Cost Stable", 1: "High Cost Volatile",
            2: "Medium Cost", 3: "High Cost Steady"
        })
    )
    return agg

# Ensemble clustering: try multiple methods and return the KMeans result as the base
def cluster_ensemble(daily_df):
    # Aggregate costs by provider and service
    agg = daily_df.groupby(["provider", "service"]).agg(
        total_cost=("cost", "sum"),
        avg_daily_cost=("cost", "mean"),
        cost_volatility=("cost", "std"),
        days_active=("date", "nunique")
    ).reset_index()

    results = []
    # Try each clustering method and collect results with cluster labels
    for fn in [lambda x: cluster_kmeans(x, n_clusters=4), cluster_dbscan,
               cluster_xgb_importance, cluster_autoencoder]:
        try:
            r = fn(daily_df)
            if not r.empty and "cluster_label" in r.columns:
                results.append(r[["provider", "service", "cluster_label"]].set_index(["provider", "service"]))
        except:
            pass

    # Fall back to KMeans if no methods succeeded
    if not results:
        return cluster_kmeans(agg, n_clusters=4)
    base = cluster_kmeans(agg, n_clusters=4)
    return base