import { useEffect, useState } from "react";
import api from "../api";

export default function Orders() {
  const [orders, setOrders] = useState([]);
  const [form, setForm] = useState({ customer_name: "", product: "", quantity: 1, amount: "" });
  const [error, setError] = useState("");

  const load = () => {
    api.get("/orders?per_page=50").then(({ data }) => setOrders(data.orders));
  };

  useEffect(load, []);

  const handleChange = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    try {
      await api.post("/orders", form);
      setForm({ customer_name: "", product: "", quantity: 1, amount: "" });
      load();
    } catch (err) {
      setError(err.response?.data?.error || "Failed to create order");
    }
  };

  return (
    <div style={{ padding: 24 }}>
      <h2>Orders</h2>

      <form onSubmit={handleSubmit} style={{ display: "flex", gap: 8, marginBottom: 24, flexWrap: "wrap" }}>
        <input name="customer_name" placeholder="Customer name" value={form.customer_name} onChange={handleChange} required />
        <input name="product" placeholder="Product" value={form.product} onChange={handleChange} required />
        <input name="quantity" type="number" min="1" placeholder="Qty" value={form.quantity} onChange={handleChange} required />
        <input name="amount" type="number" step="0.01" placeholder="Amount" value={form.amount} onChange={handleChange} required />
        <button type="submit">Add order</button>
      </form>
      {error && <p style={{ color: "red" }}>{error}</p>}

      <table width="100%" cellPadding="6" style={{ borderCollapse: "collapse" }}>
        <thead>
          <tr style={{ textAlign: "left", borderBottom: "1px solid #ddd" }}>
            <th>Customer</th><th>Product</th><th>Qty</th><th>Amount</th><th>Status</th><th>Created</th>
          </tr>
        </thead>
        <tbody>
          {orders.map((o) => (
            <tr key={o.id} style={{ borderBottom: "1px solid #eee" }}>
              <td>{o.customer_name}</td>
              <td>{o.product}</td>
              <td>{o.quantity}</td>
              <td>${o.amount}</td>
              <td>{o.status}</td>
              <td>{new Date(o.created_at).toLocaleDateString()}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
