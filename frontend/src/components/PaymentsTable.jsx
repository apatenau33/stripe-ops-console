function formatDate(iso) {
  const d = new Date(iso);
  return d.toISOString().slice(0, 16).replace("T", " ");
}

export default function PaymentsTable({ payments }) {
  return (
    <table className="payments-table">
      <thead>
        <tr>
          <th>Date</th>
          <th>Description</th>
          <th>Status</th>
          <th>Amount</th>
        </tr>
      </thead>
      <tbody>
        {payments.map((p) => (
          <tr key={p.id} className={p.source !== "seed" ? "row-highlight" : undefined}>
            <td>{formatDate(p.created_at)}</td>
            <td>{p.description || "—"}</td>
            <td>
              <span className={`status-pill status-${p.status}`}>{p.status}</span>
            </td>
            <td className="amount">${p.amount.toFixed(2)}</td>
          </tr>
        ))}
        {payments.length === 0 && (
          <tr>
            <td colSpan={4} className="muted" style={{ textAlign: "center", padding: "2rem" }}>
              No payments yet.
            </td>
          </tr>
        )}
      </tbody>
    </table>
  );
}
