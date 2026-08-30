import { useEffect, useState } from "react";

import Navbar from "../components/Navbar";
import LoadingScreen from "../components/LoadingScreen";
import StatusBadge from "../components/StatusBadge";

import { exceptionApi } from "../services/api";

function Audit() {
  const [exceptions, setExceptions] = useState([]);
  const [selectedCase, setSelectedCase] = useState(null);
  const [auditEntries, setAuditEntries] = useState([]);
  const [loading, setLoading] = useState(true);
  const [auditLoading, setAuditLoading] = useState(false);
  const [error, setError] = useState("");

  const loadCases = async () => {
    setLoading(true);
    setError("");

    try {
      const response = await exceptionApi.getAll();

      setExceptions(response.data || []);
    } catch (err) {
      console.error("Audit case loading failed:", err);

      setError(
        "Unable to load exception cases for audit review.",
      );
    } finally {
      setLoading(false);
    }
  };

  const loadAudit = async (exceptionCase) => {
    setSelectedCase(exceptionCase);
    setAuditLoading(true);
    setAuditEntries([]);
    setError("");

    try {
      const response =
        await exceptionApi.getAudit(
          exceptionCase.case_id,
        );

      const data = response.data;

      if (Array.isArray(data)) {
        setAuditEntries(data);
      } else if (Array.isArray(data?.audit_entries)) {
        setAuditEntries(data.audit_entries);
      } else if (Array.isArray(data?.entries)) {
        setAuditEntries(data.entries);
      } else {
        setAuditEntries([]);
      }
    } catch (err) {
      console.error("Audit loading failed:", err);

      setError(
        "Unable to load the audit history for this case.",
      );
    } finally {
      setAuditLoading(false);
    }
  };

  useEffect(() => {
    loadCases();
  }, []);

  if (loading) {
    return (
      <LoadingScreen message="Loading audit records..." />
    );
  }

  return (
    <div className="application-shell">
      <Navbar />

      <main className="application-main">
        <header className="page-header">
          <div>
            <p className="page-eyebrow">
              GOVERNANCE & AUDIT
            </p>

            <h1>Audit Trail</h1>

            <p className="page-description">
              Review the recorded history of exception
              cases and operational actions.
            </p>
          </div>

          <div className="system-status">
            <span className="system-status-dot system-status-healthy" />
            <span>Audit system active</span>
          </div>
        </header>

        {error && (
          <div className="dashboard-error">
            <strong>Audit information unavailable</strong>
            <span>{error}</span>

            <button
              type="button"
              onClick={loadCases}
            >
              Retry
            </button>
          </div>
        )}

        <section className="audit-layout">
          <div className="dashboard-panel audit-cases-panel">
            <div className="panel-header">
              <div>
                <p className="panel-eyebrow">
                  EXCEPTION CASES
                </p>

                <h2>Select a case</h2>
              </div>

              <span className="panel-count">
                {exceptions.length}
              </span>
            </div>

            {exceptions.length === 0 ? (
              <div className="empty-state">
                <div className="empty-state-icon">
                  ✓
                </div>

                <h3>No cases available</h3>

                <p>
                  There are currently no exception cases
                  available for audit review.
                </p>
              </div>
            ) : (
              <div className="audit-case-list">
                {exceptions.map((exception) => {
                  const isSelected =
                    selectedCase?.case_id ===
                    exception.case_id;

                  return (
                    <button
                      type="button"
                      key={exception.case_id}
                      className={`audit-case-item ${
                        isSelected
                          ? "selected"
                          : ""
                      }`}
                      onClick={() =>
                        loadAudit(exception)
                      }
                    >
                      <div>
                        <span className="exception-case-id">
                          {exception.case_id}
                        </span>

                        <strong>
                          {exception.reason ||
                            "Exception case"}
                        </strong>
                      </div>

                      <StatusBadge
                        status={exception.status}
                      />
                    </button>
                  );
                })}
              </div>
            )}
          </div>

          <div className="dashboard-panel audit-history-panel">
            {!selectedCase ? (
              <div className="audit-placeholder">
                <div className="audit-placeholder-icon">
                  ◷
                </div>

                <h2>Audit history</h2>

                <p>
                  Select an exception case to view its
                  recorded audit history.
                </p>
              </div>
            ) : (
              <>
                <div className="panel-header">
                  <div>
                    <p className="panel-eyebrow">
                      CASE AUDIT
                    </p>

                    <h2>
                      {selectedCase.case_id}
                    </h2>

                    <p className="audit-case-reason">
                      {selectedCase.reason ||
                        "Exception case"}
                    </p>
                  </div>

                  <StatusBadge
                    status={selectedCase.status}
                  />
                </div>

                {auditLoading ? (
                  <div className="audit-loading">
                    <div className="loading-spinner" />
                    <p>
                      Loading recorded actions...
                    </p>
                  </div>
                ) : auditEntries.length === 0 ? (
                  <div className="empty-state">
                    <div className="empty-state-icon">
                      ○
                    </div>

                    <h3>No audit entries</h3>

                    <p>
                      No audit history was returned for
                      this exception case.
                    </p>
                  </div>
                ) : (
                  <div className="audit-timeline">
                    {auditEntries.map(
                      (entry, index) => {
                        const timestamp =
                            entry.changed_at ||
                            entry.timestamp ||
                            entry.created_at ||
                            entry.occurred_at ||
                            entry.time;

                        const actor =
                            
                            entry.actor_employee_id ||
                            entry.actor ||
                            entry.employee_id ||
                            entry.performed_by ||
                            "System";

                        const formattedDateTime = timestamp
                            ? new Date(timestamp).toLocaleString("en-IN", {
                                day: "2-digit",
                                month: "short",
                                year: "numeric",
                                hour: "2-digit",
                                minute: "2-digit",
                                hour12: true,
                                })
                            : "";
                          
                          
   
                        const action =
                          entry.action ||
                          entry.event ||
                          entry.operation ||
                          "Recorded action";

                        const details =
                          entry.details ||
                          entry.description ||
                          entry.message ||
                          "";

                        return (
                          <article
                            className="audit-entry"
                            key={
                              entry.id ||
                              entry.audit_id ||
                              `${selectedCase.case_id}-${index}`
                            }
                          >
                            <div className="audit-entry-marker">
                              <span />
                            </div>

                            <div className="audit-entry-content">
                              <div className="audit-entry-top">
                                <strong>
                                  {action}
                                </strong>

                                {timestamp && (
                                    <time dateTime={String(timestamp)}>
                                        {new Date(timestamp).toLocaleString("en-IN", {
                                            day: "2-digit",
                                            month: "short",
                                            year: "numeric",
                                            hour: "2-digit",
                                            minute: "2-digit",
                                            second: "2-digit",
                                        })}
          
                                    </time>
                                )}
                              </div>

                              <p>
                                {details ||
                                  "Operational action recorded."}
                              </p>

                              <span className="audit-actor">
                                Actor: {actor}
                              </span>
                            </div>
                          </article>
                        );
                      },
                    )}
                  </div>
                )}
              </>
            )}
          </div>
        </section>
      </main>
    </div>
  );
}

export default Audit;