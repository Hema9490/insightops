"""
Anomaly detection on daily aggregated order metrics.

IsolationForest proposes candidates; a robust median/MAD band confirms them,
so ordinary days are not flagged and the expected range is never negative.
Returns an empty list when there is too little data.
"""
import numpy as np
from sklearn.ensemble import IsolationForest


def detect_anomalies(daily_values, dates, contamination=0.1, k=3.0):
    """
    daily_values: list[float] - e.g. daily order counts or daily revenue
    dates: list[date] - matching dates for daily_values
    Returns list of dicts: {date, value, is_anomaly, expected_low, expected_high}
    """
    n = len(daily_values)
    if n < 8:
        return []

    values = np.array(daily_values, dtype=float)
    X = values.reshape(-1, 1)

    model = IsolationForest(contamination=contamination, random_state=42)
    model.fit(X)
    preds = model.predict(X)  # -1 = anomaly, 1 = normal

    # Robust band: median +/- k * scaled MAD (1.4826 makes MAD comparable to std)
    median = float(np.median(values))
    mad = float(np.median(np.abs(values - median)))
    sigma = max(1.4826 * mad, 1.0)  # floor avoids a zero-width band
    expected_low = max(0.0, median - k * sigma)
    expected_high = median + k * sigma

    results = []
    for date, value, pred in zip(dates, daily_values, preds):
        outside = value < expected_low or value > expected_high
        results.append({
            "date": date,
            "value": value,
            "is_anomaly": bool(pred == -1 and outside),
            "expected_low": round(expected_low, 2),
            "expected_high": round(expected_high, 2),
        })
    return results
