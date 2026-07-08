# ML module initialization: expose forecasting, anomaly detection, and clustering functions
from ml.forecaster import ensemble_forecast, forecast_prophet, forecast_xgboost, forecast_linear, forecast_monthly_costs_xgb
from ml.anomaly import ensemble_anomaly, detect_iforest, detect_xgb_anomaly, detect_autoencoder, detect_anomalies_isolation_forest
from ml.clustering import cluster_kmeans, cluster_dbscan, cluster_xgb_importance