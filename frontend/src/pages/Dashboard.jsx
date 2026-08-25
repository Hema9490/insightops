import { useEffect, useState } from "react";
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from "recharts";
import api from "../api";

export default function Dashboard() {
  const [summary, setSummary] = useState(null);
  const [series, setSeries] = useState([]);
  const [anomalies, setAnomalies] = useState([]);

  useEffect(() => {
    api.get("/analytics/summary").then(({ data }) => setSummary(data));
    api.get("/analytics/timeseries?days=30").then(({ data }) => setSeries(data.data));
    api.get("/analytics/anomalies?days=30").then(({ data }) => setAnomalies(data));
  }, []);

  return (
    <div style={{ padding: 24 }}>
      <h2>Dashboard</h2>

      {summary && (
        <div style={{ display: "flex", gap: 24, marginBottom: 24 }}>
          <div style={{ border: "1px solid #ddd", padding: 16, borderRadius: 8 }}>
            <div>Total Orders</div>
            <strong style={{ fontSize: 24 }}>{summary.total_orders}</strong>
          </div>
          <div style={{ border: "1px solid #ddd", padding: 16, borderRadius: 8 }}>
            <div>Total Revenue</div>
            <strong style={{ fontSize: 24 }}>${summary.total_revenue}</strong>
          </div>
        </div>
      )}

      <h3>Orders — last 30 days</h3>
      <ResponsiveContainer width="100%" height={300}>
        <LineChart data={series}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="date" />
          <YAxis />
          <Tooltip />
          <Line type="monotone" dataKey="order_count" stroke="#4f46e5" name="Orders" />
        </LineChart>
      </ResponsiveContainer>

      <h3>Anomaly Alerts</h3>
      {anomalies.length === 0 ? (
        <p>No anomalies detected in the last 30 days.</p>
      ) : (
        <ul>
          {anomalies.map((a) => (
            <li key={a.id}>
              {a.date} — {a.metric} = {a.value} (expected {a.expected_low}–{a.expected_high})
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
