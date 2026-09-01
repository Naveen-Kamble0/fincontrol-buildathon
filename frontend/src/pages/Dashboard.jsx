import { useEffect, useState } from "react";

import Navbar from "../components/Navbar";
import ExceptionCard from "../components/ExceptionCard";
import LoadingScreen from "../components/LoadingScreen";
import StatusBadge from "../components/StatusBadge";
import { exceptionApi, healthApi } from "../services/api";

import "./Dashboard.css";

function Dashboard() {
  const [exceptions, setExceptions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [backendStatus, setBackendStatus] = useState("checking");
  const [error, setError] = useState("");
  const [selectedException, setSelectedException] =
    useState(null);

  const loadDashboard = async () => {
    setLoading(true);
    setError("");

    try {
      const [
        healthResponse,
        exceptionResponse,
      ] = await Promise.all([
        healthApi.check(),
        exceptionApi.getAll(),
      ]);

      if (
        healthResponse.data?.status ===
        "healthy"
      ) {
        setBackendStatus("healthy");
      } else {
        setBackendStatus("unknown");
      }

      setExceptions(
        exceptionResponse.data || [],
      );
    } catch (err) {
      console.error(
        "Dashboard loading failed:",
        err,
      );

      setBackendStatus("offline");

      if (err.response?.status === 401) {
        setError(
          "Your employee session has expired. Please sign in again.",
        );
      } else if (err.response?.status === 403) {
        setError(
          "You are not authorized to view exception cases.",
        );
      } else {
        setError(
          "Unable to load FinControl AI data from the backend.",
        );
      }
    } finally {
      setLoading(false);
    }
  };

  const handleOpenCase = (exception) => {
    setSelectedException(exception);
  };

  useEffect(() => {
    const loadInitialDashboard = async () => {
      await loadDashboard();
    };

    loadInitialDashboard();
  }, []);

  if (loading) {
    return (
      <LoadingScreen
        message="Loading operations dashboard..."
      />
    );
  }

  const totalExceptions =
    exceptions.length;

  const openExceptions =
    exceptions.filter(
      (exception) =>
        exception.status === "open",
    ).length;

  const assignedExceptions =
    exceptions.filter(
      (exception) =>
        exception.status === "assigned",
    ).length;

  const investigatingExceptions =
    exceptions.filter(
      (exception) =>
        exception.status === "investigating",
    ).length;

  const humanReviewCases =
    exceptions.filter(
      (exception) =>
        exception.requires_human_review === true,
    ).length;

  const criticalCases =
    exceptions.filter(
      (exception) =>
        exception.priority === "critical",
    ).length;

  const recentExceptions = [...exceptions]
    .reverse()
    .slice(0, 5);

  return (
    <div className="app-shell">
      <Navbar />

      <main className="app-main dashboard-page">

        {/* =========================
            HEADER
        ========================= */}

        <header className="dashboard-hero">
          <div>
            <div className="dashboard-eyebrow">
              <span className="eyebrow-line" />
              FINANCIAL OPERATIONS
            </div>

            <h1>
              Operations Dashboard
            </h1>

            <p>
              Centralized visibility into
              reconciliation, exceptions,
              operational activity, and
              system health.
            </p>
          </div>

          <div
            className={`system-health system-health-${backendStatus}`}
          >
            <span className="health-indicator" />

            <div>
              <strong>
                {backendStatus ===
                "healthy"
                  ? "Systems operational"
                  : backendStatus ===
                      "checking"
                    ? "Checking systems"
                    : "Backend unavailable"}
              </strong>

              <span>
                FinControl AI core services
              </span>
            </div>
          </div>
        </header>

        {/* =========================
            ERROR
        ========================= */}

        {error && (
          <div className="dashboard-alert">
            <div className="alert-icon">
              !
            </div>

            <div className="alert-content">
              <strong>
                Unable to load some data
              </strong>

              <span>{error}</span>
            </div>

            <button
              type="button"
              onClick={loadDashboard}
              className="alert-retry"
            >
              Retry
            </button>
          </div>
        )}

        {/* =========================
            KPI CARDS
        ========================= */}

        <section className="dashboard-kpi-grid">

          <div className="dashboard-kpi-card">
            <div className="kpi-top">
              <span className="kpi-label">
                TOTAL EXCEPTIONS
              </span>

              <span className="kpi-icon kpi-icon-blue">
                !
              </span>
            </div>

            <strong className="kpi-value">
              {totalExceptions}
            </strong>

            <span className="kpi-description">
              All stored exception cases
            </span>
          </div>

          <div className="dashboard-kpi-card">
            <div className="kpi-top">
              <span className="kpi-label">
                OPEN CASES
              </span>

              <span className="kpi-icon kpi-icon-orange">
                ○
              </span>
            </div>

            <strong className="kpi-value">
              {openExceptions}
            </strong>

            <span className="kpi-description">
              Awaiting operational assignment
            </span>
          </div>

          <div className="dashboard-kpi-card">
            <div className="kpi-top">
              <span className="kpi-label">
                INVESTIGATING
              </span>

              <span className="kpi-icon kpi-icon-purple">
                ⌕
              </span>
            </div>

            <strong className="kpi-value">
              {investigatingExceptions}
            </strong>

            <span className="kpi-description">
              Cases currently under review
            </span>
          </div>

          <div className="dashboard-kpi-card">
            <div className="kpi-top">
              <span className="kpi-label">
                HUMAN REVIEW
              </span>

              <span className="kpi-icon kpi-icon-green">
                ◉
              </span>
            </div>

            <strong className="kpi-value">
              {humanReviewCases}
            </strong>

            <span className="kpi-description">
              Cases requiring human attention
            </span>
          </div>

        </section>

        {/* =========================
            MAIN CONTENT
        ========================= */}

        <section className="dashboard-content-grid">

          {/* RECENT EXCEPTIONS */}

          <div className="dashboard-main-panel">

            <div className="dashboard-panel-header">
              <div>
                <span className="dashboard-section-label">
                  EXCEPTION MONITOR
                </span>

                <h2>
                  Recent exception cases
                </h2>

                <p>
                  Latest reconciliation exceptions
                  requiring operational visibility.
                </p>
              </div>

              <div className="case-count-badge">
                {totalExceptions} cases
              </div>
            </div>

            {recentExceptions.length === 0 ? (
              <div className="dashboard-empty">

                <div className="empty-check">
                  ✓
                </div>

                <h3>
                  No exception cases
                </h3>

                <p>
                  The reconciliation engine
                  currently has no stored
                  exceptions requiring
                  investigation.
                </p>

                <span className="empty-status">
                  SYSTEM CLEAR
                </span>

              </div>
            ) : (
              <div className="dashboard-exception-list">
                {recentExceptions.map(
                  (exception) => (
                    <ExceptionCard
                      key={exception.case_id}
                      exception={exception}
                      onOpen={handleOpenCase}
                    />
                  ),
                )}
              </div>
            )}

          </div>

          {/* RIGHT PANEL */}

          <aside className="dashboard-right-column">

            {/* OPERATIONAL BREAKDOWN */}

            <div className="dashboard-side-card">

              <div className="dashboard-side-header">
                <div>
                  <span className="dashboard-section-label">
                    CASE BREAKDOWN
                  </span>

                  <h2>
                    Operational status
                  </h2>
                </div>

                <span className="side-card-icon">
                  ◌
                </span>
              </div>

              <div className="status-breakdown">

                <div className="status-row">
                  <div className="status-name">
                    <span className="status-dot status-dot-open" />
                    Open
                  </div>

                  <strong>
                    {openExceptions}
                  </strong>
                </div>

                <div className="status-row">
                  <div className="status-name">
                    <span className="status-dot status-dot-assigned" />
                    Assigned
                  </div>

                  <strong>
                    {assignedExceptions}
                  </strong>
                </div>

                <div className="status-row">
                  <div className="status-name">
                    <span className="status-dot status-dot-investigating" />
                    Investigating
                  </div>

                  <strong>
                    {investigatingExceptions}
                  </strong>
                </div>

                <div className="status-row">
                  <div className="status-name">
                    <span className="status-dot status-dot-critical" />
                    Critical
                  </div>

                  <strong>
                    {criticalCases}
                  </strong>
                </div>

              </div>

            </div>

            {/* SYSTEM INFORMATION */}

            <div className="dashboard-ai-card">

              <div className="ai-card-header">
                <div className="ai-mark">
                  FC
                </div>

                <div>
                  <span>
                    FINCONTROL CORE
                  </span>

                  <strong>
                    Deterministic reconciliation
                  </strong>
                </div>
              </div>

              <p>
                Financial matching decisions
                are performed by the
                reconciliation engine using
                deterministic rules. AI
                assistance does not
                independently determine
                financial reconciliation
                outcomes.
              </p>

              <div className="ai-card-footer">
                <span className="ai-status-dot" />
                Core reconciliation engine active
              </div>

            </div>

          </aside>

        </section>

        {/* =========================
            FOOTER STATUS
        ========================= */}

        <section className="dashboard-footer-status">

          <div>
            <span className="footer-status-dot" />

            <strong>
              FinControl AI operational environment
            </strong>

            <span>
              Secure employee workspace
            </span>
          </div>

          <span className="dashboard-refresh">
            Data loaded from live backend
          </span>

        </section>

        {/* =========================
            CASE DETAIL MODAL
        ========================= */}

        {selectedException && (
          <div
            className="case-modal-backdrop"
            onClick={() =>
              setSelectedException(null)
            }
          >
            <section
              className="case-modal"
              role="dialog"
              aria-modal="true"
              aria-labelledby="case-modal-title"
              onClick={(event) =>
                event.stopPropagation()
              }
            >

              <div className="case-modal-header">
                <div>
                  <span className="dashboard-section-label">
                    EXCEPTION CASE
                  </span>

                  <h2 id="case-modal-title">
                    {selectedException.case_id}
                  </h2>
                </div>

                <button
                  type="button"
                  className="case-modal-close"
                  onClick={() =>
                    setSelectedException(null)
                  }
                  aria-label="Close case details"
                >
                  ×
                </button>
              </div>

              <div className="case-modal-status">
                <StatusBadge
                  status={
                    selectedException.status
                  }
                />
              </div>

              <div className="case-modal-reason">
                <span>CASE REASON</span>

                <strong>
                  {selectedException.reason ||
                    "Exception case"}
                </strong>
              </div>

              <div className="case-modal-details">

                <div>
                  <span>
                    Transaction
                  </span>

                  <strong>
                    {
                      selectedException.transaction_id
                    }
                  </strong>
                </div>

                <div>
                  <span>Priority</span>

                  <strong>
                    {
                      selectedException.priority
                    }
                  </strong>
                </div>

                <div>
                  <span>
                    Reconciliation
                  </span>

                  <strong>
                    {String(
                      selectedException.reconciliation_status ||
                        "",
                    ).replace(
                      /_/g,
                      " ",
                    )}
                  </strong>
                </div>

                <div>
                  <span>
                    Assigned to
                  </span>

                  <strong>
                    {selectedException.assigned_to ||
                      "Unassigned"}
                  </strong>
                </div>

              </div>

              <div className="case-modal-review">
                <span className="case-modal-review-dot" />

                <span>
                  {selectedException.requires_human_review
                    ? "Human review required"
                    : "Automated review"}
                </span>
              </div>

              <div className="case-modal-footer">
                <span>
                  Case details loaded from live
                  backend data.
                </span>

                <button
                  type="button"
                  className="case-modal-action"
                  onClick={() =>
                    setSelectedException(null)
                  }
                >
                  Close
                </button>
              </div>

            </section>
          </div>
        )}

      </main>
    </div>
  );
}

export default Dashboard;