import { useEffect, useState } from "react";
import { api } from "../lib/api.js";
import { subscribeToPayments } from "../lib/ws.js";
import StatCard from "../components/StatCard.jsx";
import PaymentsTable from "../components/PaymentsTable.jsx";
import AskBox from "../components/AskBox.jsx";

export default function Dashboard({ token, onLogout }) {
  const [me, setMe] = useState(null);
  const [payments, setPayments] = useState([]);
  const [stats, setStats] = useState(null);
  const [liveFlash, setLiveFlash] = useState(false);
  const [simulating, setSimulating] = useState(false);

  async function refresh() {
    const [p, s] = await Promise.all([api.payments(100), api.stats()]);
    setPayments(p);
    setStats(s);
  }

  useEffect(() => {
    api.me().then(setMe).catch(() => {});
    refresh().catch(() => {});
  }, []);

  useEffect(() => {
    const unsubscribe = subscribeToPayments(token, (event) => {
      if (event.type === "payment.created") {
        setPayments((prev) => [event.payment, ...prev].slice(0, 100));
        setStats((prev) =>
          prev
            ? {
                ...prev,
                gross_volume: +(prev.gross_volume + event.payment.amount).toFixed(2),
                transaction_count: prev.transaction_count + 1,
                record_count: prev.record_count + 1,
                average_payment: +(
                  (prev.gross_volume + event.payment.amount) /
                  (prev.transaction_count + 1)
                ).toFixed(2),
              }
            : prev
        );
        setLiveFlash(true);
        setTimeout(() => setLiveFlash(false), 1200);
      }
    });
    return unsubscribe;
  }, [token]);

  async function handleSimulate() {
    setSimulating(true);
    try {
      await api.simulatePayment();
      // No need to manually update state here - the WebSocket broadcast
      // (triggered by the same endpoint) will push the update live.
    } catch (err) {
      console.error(err);
    } finally {
      setSimulating(false);
    }
  }

  return (
    <div className="dashboard">
      <header className="dashboard-header">
        <div>
          <h1>Stripe Payments</h1>
          <p className="muted">
            {me ? `Signed in as ${me.email}` : "Loading..."}
            {liveFlash && <span className="live-dot"> ● live update</span>}
          </p>
        </div>
        <div className="header-actions">
          <button onClick={handleSimulate} disabled={simulating}>
            {simulating ? "Sending..." : "Simulate Payment"}
          </button>
          <button className="secondary" onClick={onLogout}>
            Sign out
          </button>
        </div>
      </header>

      {stats && (
        <div className="stats-grid">
          <StatCard label="Gross volume" value={`$${stats.gross_volume.toFixed(2)}`} />
          <StatCard label="Transactions" value={stats.transaction_count} />
          <StatCard label="Average payment" value={`$${stats.average_payment.toFixed(2)}`} />
          <StatCard label="Records in database" value={stats.record_count} />
        </div>
      )}

      <AskBox />

      <div className="table-card">
        <PaymentsTable payments={payments} />
      </div>
    </div>
  );
}
