"""
Lightweight anomaly detection on daily aggregated order metrics using
scikit-learn's IsolationForest. Falls back gracefully with too little data.
"""
import numpy as np
from sklearn.ensemble import IsolationForest


def detect_anomalies(daily_values, dates, contamination=0.1):
    """
    daily_values: list[float] - e.g. daily order counts or daily revenue
    dates: list[date] - matching dates for daily_values
    Returns list of dicts: {date, value, is_anomaly, expected_low, expected_high}
    """
    n = len(daily_values)
    if n < 8:
        return []

    X = np.array(daily_values).reshape(-1, 1)

    model = IsolationForest(contamination=contamination, random_state=42)
    model.fit(X)
    preds = model.predict(X)  # -1 = anomaly, 1 = normal

    mean = float(np.mean(daily_values))
    std = float(np.std(daily_values)) or 1.0
    expected_low = mean - 2 * std
    expected_high = mean + 2 * std

    results = []
    for date, value, pred in zip(dates, daily_values, preds):
        results.append({
            "date": date,
            "value": value,
            "is_anomaly": bool(pred == -1),
            "expected_low": round(expected_low, 2),
            "expected_high": round(expected_high, 2),
        })
    return results
