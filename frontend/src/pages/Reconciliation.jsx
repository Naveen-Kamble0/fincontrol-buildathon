import { useState } from "react";

import Navbar from "../components/Navbar";
import LoadingScreen from "../components/LoadingScreen";
import StatusBadge from "../components/StatusBadge";
import "./Reconciliation.css";
import { reconciliationApi } from "../services/api";

function Reconciliation() {
  const [mode, setMode] = useState("database");

  const [transactionJson, setTransactionJson] = useState("");
  const [settlementJson, setSettlementJson] = useState("");

  const [results, setResults] = useState([]);
  const [summary, setSummary] = useState(null);

  const [databaseCounts, setDatabaseCounts] = useState(null);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [completed, setCompleted] = useState(false);

  const runDatabaseReconciliation = async () => {
    setLoading(true);
    setError("");
    setCompleted(false);
    setResults([]);
    setSummary(null);
    setDatabaseCounts(null);

    try {
      const response =
        await reconciliationApi.reconcileDatabase();

      const data = response.data;

      setResults(data.results || []);
      setSummary(data.summary || null);

      setDatabaseCounts({
        transactions: data.transaction_count || 0,
        settlements: data.settlement_count || 0,
        records: data.record_count || 0,
        exceptions: data.exception_case_count || 0,
      });

      setCompleted(true);
    } catch (err) {
      console.error(
        "Database reconciliation failed:",
        err,
      );

      if (err.response?.data?.detail) {
        setError(err.response.data.detail);
      } else if (err.response?.status === 401) {
        setError(
          "Your employee session has expired. Please sign in again.",
        );
      } else {
        setError(
          "Unable to run database reconciliation.",
        );
      }
    } finally {
      setLoading(false);
    }
  };

  const runManualReconciliation = async () => {
    setError("");
    setCompleted(false);
    setResults([]);
    setSummary(null);

    let transactions;
    let settlements;

    try {
      transactions = JSON.parse(
        transactionJson || "[]",
      );

      settlements = JSON.parse(
        settlementJson || "[]",
      );
    } catch {
      setError(
        "The transaction or settlement JSON is invalid. Please check the format.",
      );
      return;
    }

    if (!Array.isArray(transactions)) {
      setError(
        "Transactions must be provided as a JSON array.",
      );
      return;
    }

    if (!Array.isArray(settlements)) {
      setError(
        "Settlements must be provided as a JSON array.",
      );
      return;
    }

    setLoading(true);

    try {
      const response =
        await reconciliationApi.reconcile({
          transactions,
          settlements,
        });

      const data = response.data;

      setResults(data.results || []);
      setSummary(data.summary || null);

      setCompleted(true);
    } catch (err) {
      console.error(
        "Manual reconciliation failed:",
        err,
      );

      if (err.response?.data?.detail) {
        setError(err.response.data.detail);
      } else if (err.response?.status === 401) {
        setError(
          "Your employee session has expired. Please sign in again.",
        );
      } else if (err.response?.status === 422) {
        setError(
          "One or more records failed backend validation.",
        );
      } else {
        setError(
          "Unable to run manual reconciliation.",
        );
      }
    } finally {
      setLoading(false);
    }
  };

  const handleRunReconciliation = () => {
    if (mode === "database") {
      runDatabaseReconciliation();
    } else {
      runManualReconciliation();
    }
  };

  const formatAmount = (
    amountMinor,
    currency,
  ) => {
    if (amountMinor === null || amountMinor === undefined) {
      return "—";
    }

    const amount = Number(amountMinor) / 100;

    return `${currency || "INR"} ${amount.toLocaleString(
      "en-IN",
      {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
      },
    )}`;
  };

  const statusCounts = results.reduce(
    (counts, result) => {
      counts[result.status] =
        (counts[result.status] || 0) + 1;

      return counts;
    },
    {},
  );

  if (loading) {
    return (
      <LoadingScreen message="Running deterministic reconciliation..." />
    );
  }

  return (
    <div className="app-shell">
      <Navbar />

      <main className="app-main reconciliation-page">
        <header className="reconciliation-hero">
          <div>
            <p className="page-eyebrow">
              FINANCIAL CONTROL
            </p>

            <h1>Reconciliation</h1>

            <p className="page-description">
              Compare internal transactions against
              external settlement records using the
              deterministic reconciliation engine.
            </p>
          </div>

          <div className="reconciliation-engine-status">
            <span className="engine-status-dot" />

            <div>
              <strong>
                Deterministic Engine
              </strong>

              <span>
                No LLM decision-making
              </span>
            </div>
          </div>
        </header>

        <section className="reconciliation-control-panel">
          <div className="reconciliation-mode-header">
            <div>
              <p className="panel-eyebrow">
                RECONCILIATION SOURCE
              </p>

              <h2>
                Choose how records are reconciled
              </h2>
            </div>
          </div>

          <div className="reconciliation-mode-switch">
            <button
              type="button"
              className={
                mode === "database"
                  ? "mode-button active"
                  : "mode-button"
              }
              onClick={() => {
                setMode("database");
                setError("");
                setCompleted(false);
              }}
            >
              <span className="mode-button-icon">
                DB
              </span>

              <span>
                <strong>
                  Database reconciliation
                </strong>

                <small>
                  Use records already stored in PostgreSQL
                </small>
              </span>
            </button>

            <button
              type="button"
              className={
                mode === "manual"
                  ? "mode-button active"
                  : "mode-button"
              }
              onClick={() => {
                setMode("manual");
                setError("");
                setCompleted(false);
              }}
            >
              <span className="mode-button-icon">
                JSON
              </span>

              <span>
                <strong>
                  Manual reconciliation
                </strong>

                <small>
                  Supply transaction and settlement records
                </small>
              </span>
            </button>
          </div>

          {mode === "manual" && (
            <div className="manual-input-grid">
              <div className="json-input-card">
                <div className="json-input-header">
                  <div>
                    <span className="input-label">
                      INTERNAL TRANSACTIONS
                    </span>

                    <p>
                      JSON array of transaction records
                    </p>
                  </div>
                </div>

                <textarea
                  value={transactionJson}
                  onChange={(event) =>
                    setTransactionJson(
                      event.target.value,
                    )
                  }
                  placeholder={`[
  {
    "transaction_id": "TXN-001",
    "merchant_id": "MERCHANT-001",
    "amount_minor": 10000,
    "currency": "INR",
    "transaction_type": "payment",
    "status": "successful",
    "occurred_at": "2026-08-25T10:30:00+00:00"
  }
]`}
                  spellCheck="false"
                />
              </div>

              <div className="json-input-card">
                <div className="json-input-header">
                  <div>
                    <span className="input-label">
                      EXTERNAL SETTLEMENTS
                    </span>

                    <p>
                      JSON array of settlement records
                    </p>
                  </div>
                </div>

                <textarea
                  value={settlementJson}
                  onChange={(event) =>
                    setSettlementJson(
                      event.target.value,
                    )
                  }
                  placeholder={`[
  {
    "settlement_id": "SET-001",
    "transaction_id": "TXN-001",
    "settled_amount_minor": 10000,
    "currency": "INR",
    "settlement_status": "settled",
    "settled_at": "2026-08-25T11:00:00+00:00"
  }
]`}
                  spellCheck="false"
                />
              </div>
            </div>
          )}

          {mode === "database" && (
            <div className="database-source-notice">
              <div className="database-source-icon">
                DB
              </div>

              <div>
                <strong>
                  PostgreSQL records will be used
                </strong>

                <p>
                  The backend will retrieve stored
                  transactions and settlements and pass
                  them to the reconciliation engine.
                </p>
              </div>
            </div>
          )}

          {error && (
            <div className="reconciliation-error">
              <strong>
                Reconciliation failed
              </strong>

              <span>{error}</span>
            </div>
          )}

          <div className="reconciliation-action-row">
            <button
              type="button"
              className="primary-action-button"
              onClick={handleRunReconciliation}
            >
              Run reconciliation
            </button>

            {completed && (
              <span className="completion-message">
                ✓ Reconciliation completed successfully
              </span>
            )}
          </div>
        </section>

        {summary && (
          <section className="reconciliation-summary">
            <div className="summary-header">
              <div>
                <p className="panel-eyebrow">
                  RUN SUMMARY
                </p>

                <h2>
                  Reconciliation results
                </h2>
              </div>

              <span className="summary-status">
                COMPLETED
              </span>
            </div>

            <div className="summary-grid">
              <div className="summary-card">
                <span>Total records</span>

                <strong>
                  {summary.total_records}
                </strong>
              </div>

              <div className="summary-card">
                <span>Matched</span>

                <strong>
                  {summary.matched_records}
                </strong>
              </div>

              <div className="summary-card">
                <span>Exceptions</span>

                <strong>
                  {summary.exception_records}
                </strong>
              </div>

              <div className="summary-card">
                <span>Match rate</span>

                <strong>
                  {summary.match_rate}%
                </strong>
              </div>

              <div className="summary-card">
                <span>Unresolved</span>

                <strong>
                  {summary.unresolved_records}
                </strong>
              </div>
            </div>

            {databaseCounts && (
              <div className="database-count-row">
                <span>
                  Transactions read:{" "}
                  <strong>
                    {databaseCounts.transactions}
                  </strong>
                </span>

                <span>
                  Settlements read:{" "}
                  <strong>
                    {databaseCounts.settlements}
                  </strong>
                </span>

                <span>
                  Results generated:{" "}
                  <strong>
                    {databaseCounts.records}
                  </strong>
                </span>

                <span>
                  Exception cases created:{" "}
                  <strong>
                    {databaseCounts.exceptions}
                  </strong>
                </span>
              </div>
            )}
          </section>
        )}

        {results.length > 0 && (
          <section className="reconciliation-results-panel">
            <div className="results-header">
              <div>
                <p className="panel-eyebrow">
                  RESULT DETAILS
                </p>

                <h2>
                  Transaction reconciliation
                </h2>
              </div>

              <div className="result-counts">
                {Object.entries(statusCounts).map(
                  ([status, count]) => (
                    <span
                      key={status}
                      className="result-count-pill"
                    >
                      {status.replace(/_/g, " ")}:{" "}
                      {count}
                    </span>
                  ),
                )}
              </div>
            </div>

            <div className="results-table-wrapper">
              <table className="results-table">
                <thead>
                  <tr>
                    <th>Transaction</th>
                    <th>Status</th>
                    <th>Expected</th>
                    <th>Settled</th>
                    <th>Explanation</th>
                  </tr>
                </thead>

                <tbody>
                  {results.map((result, index) => (
                    <tr
                      key={`${result.transaction_id}-${index}`}
                    >
                      <td>
                        <strong>
                          {result.transaction_id}
                        </strong>
                      </td>

                      <td>
                        <StatusBadge
                          status={result.status}
                        />
                      </td>

                      <td>
                        {formatAmount(
                          result.expected_amount_minor,
                          result.expected_currency,
                        )}
                      </td>

                      <td>
                        {formatAmount(
                          result.settled_amount_minor,
                          result.settled_currency,
                        )}
                      </td>

                      <td className="explanation-cell">
                        {result.explanation}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        )}

        {!summary && !loading && (
          <section className="reconciliation-empty-state">
            <div className="empty-state-icon">
              ↔
            </div>

            <h2>
              Ready for reconciliation
            </h2>

            <p>
              Select a reconciliation source above and
              run the deterministic engine to generate
              results.
            </p>
          </section>
        )}
      </main>
    </div>
  );
}

export default Reconciliation;