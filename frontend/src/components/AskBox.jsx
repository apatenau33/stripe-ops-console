import { useState } from "react";
import { api } from "../lib/api.js";

const EXAMPLES = [
  "What's the total gross volume?",
  "How many payments came from Acme Corp?",
  "What was the largest payment?",
];

export default function AskBox() {
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);

  async function ask(q) {
    const question_ = q ?? question;
    if (!question_.trim()) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const res = await api.ask(question_);
      setResult(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="ask-box">
      <h2>Ask your data</h2>
      <p className="muted small">
        Ask a plain-English question. It's translated into a validated, read-only SQL query
        scoped to your own payments.
      </p>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          ask();
        }}
        className="ask-form"
      >
        <input
          type="text"
          placeholder="e.g. What's my average payment this month?"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
        />
        <button type="submit" disabled={loading}>
          {loading ? "Thinking..." : "Ask"}
        </button>
      </form>

      <div className="ask-examples">
        {EXAMPLES.map((ex) => (
          <button key={ex} className="chip" onClick={() => ask(ex)} disabled={loading}>
            {ex}
          </button>
        ))}
      </div>

      {error && <div className="error">{error}</div>}

      {result && (
        <div className="ask-result">
          <table>
            <thead>
              <tr>
                {result.columns.map((c) => (
                  <th key={c}>{c}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {result.rows.map((row, i) => (
                <tr key={i}>
                  {row.map((v, j) => (
                    <td key={j}>{v === null ? "—" : String(v)}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
          <details>
            <summary>Generated SQL</summary>
            <pre>{result.sql}</pre>
          </details>
        </div>
      )}
    </div>
  );
}
