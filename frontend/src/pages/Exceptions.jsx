import { useEffect, useMemo, useState } from "react";

import Navbar from "../components/Navbar";
import LoadingScreen from "../components/LoadingScreen";
import StatusBadge from "../components/StatusBadge";
import ExceptionCard from "../components/ExceptionCard";

import { exceptionApi } from "../services/api";

function Exceptions() {
  const [exceptions, setExceptions] = useState([]);
  const [selectedException, setSelectedException] = useState(null);

  const [loading, setLoading] = useState(true);
  const [detailsLoading, setDetailsLoading] = useState(false);

  const [error, setError] = useState("");
  const [detailsError, setDetailsError] = useState("");
  const [actionStatus, setActionStatus] = useState("");

  const [statusFilter, setStatusFilter] = useState("all");
  const [priorityFilter, setPriorityFilter] = useState("all");
  const [search, setSearch] = useState("");

  const [investigationNotes, setInvestigationNotes] = useState("");

  const employeeId =
    localStorage.getItem("fincontrol_employee_id") || "Employee";

  /* ============================================================
     LOAD EXCEPTION CASES
  ============================================================ */

  const loadExceptions = async () => {
    setLoading(true);
    setError("");

    try {
      const response = await exceptionApi.getAll();
      setExceptions(response.data || []);
    } catch (err) {
      console.error("Exception loading failed:", err);

      if (err.response?.status === 401) {
        setError(
          "Your employee session has expired. Please sign in again."
        );
      } else if (err.response?.status === 403) {
        setError(
          "You are not authorized to view exception cases."
        );
      } else if (err.response?.data?.detail) {
        setError(err.response.data.detail);
      } else {
        setError(
          "Unable to load exception cases from the backend."
        );
      }
    } finally {
      setLoading(false);
    }
  };

    useEffect(() => {
    const loadInitialExceptions = async () => {
      await loadExceptions();
    };

    loadInitialExceptions();
  }, []);

  /* ============================================================
     FILTER CASES
  ============================================================ */

  const filteredExceptions = useMemo(() => {
    const normalizedSearch = search.trim().toLowerCase();

    return exceptions.filter((exception) => {
      const matchesStatus =
        statusFilter === "all" ||
        String(exception.status || "").toLowerCase() ===
          statusFilter;

      const matchesPriority =
        priorityFilter === "all" ||
        String(exception.priority || "").toLowerCase() ===
          priorityFilter;

      const searchableText = [
        exception.case_id,
        exception.transaction_id,
        exception.reason,
        exception.status,
        exception.priority,
        exception.assigned_to,
        exception.reconciliation_status,
      ]
        .filter(Boolean)
        .join(" ")
        .toLowerCase();

      const matchesSearch =
        !normalizedSearch ||
        searchableText.includes(normalizedSearch);

      return (
        matchesStatus &&
        matchesPriority &&
        matchesSearch
      );
    });
  }, [
    exceptions,
    statusFilter,
    priorityFilter,
    search,
  ]);

  /* ============================================================
     STATUS COUNTS
  ============================================================ */

  const statusCounts = useMemo(() => {
    return exceptions.reduce((counts, exception) => {
      const status = String(
        exception.status || "unknown"
      ).toLowerCase();

      counts[status] = (counts[status] || 0) + 1;

      return counts;
    }, {});
  }, [exceptions]);

  const criticalCount = exceptions.filter(
    (exception) =>
      String(exception.priority || "").toLowerCase() ===
      "critical"
  ).length;

  const humanReviewCount = exceptions.filter(
    (exception) =>
      exception.requires_human_review === true
  ).length;

  const openCount = exceptions.filter(
    (exception) =>
      String(exception.status || "").toLowerCase() ===
      "open"
  ).length;

  const investigatingCount = exceptions.filter(
    (exception) =>
      String(exception.status || "").toLowerCase() ===
      "investigating"
  ).length;

  /* ============================================================
     OPEN CASE DETAILS
  ============================================================ */

  const handleOpenException = async (exception) => {
    if (!exception?.case_id) {
      return;
    }

    setSelectedException(exception);
    setDetailsLoading(true);
    setDetailsError("");
    setActionStatus("");

    setInvestigationNotes(
      exception.resolution_notes || ""
    );

    try {
      const response = await exceptionApi.getById(
        exception.case_id
      );

      const latestCase = response.data || exception;

      setSelectedException(latestCase);

      setInvestigationNotes(
        latestCase.resolution_notes || ""
      );
    } catch (err) {
      console.error(
        "Exception detail loading failed:",
        err
      );

      setDetailsError(
        "Unable to load the latest case details."
      );
    } finally {
      setDetailsLoading(false);
    }
  };

  /* ============================================================
     CLOSE DETAILS
  ============================================================ */

  const handleCloseDetails = () => {
    setSelectedException(null);
    setDetailsError("");
    setActionStatus("");
    setInvestigationNotes("");
  };

  /* ============================================================
     UPDATE CASE STATUS
  ============================================================ */

  const handleUpdateStatus = async (newStatus) => {
    if (!selectedException?.case_id) {
      return;
    }

    const currentStatus = String(
      selectedException.status || ""
    ).toLowerCase();

    /*
     * Frontend safety guard.
     * Backend remains the final authority.
     */
    const validTransitions = {
      open: ["investigating"],
      investigating: ["resolved", "escalated"],
      escalated: ["investigating"],
      resolved: ["closed"],
      closed: [],
    };

    if (
      !validTransitions[currentStatus]?.includes(
        newStatus
      )
    ) {
      setDetailsError(
        `This action is not available from ${
          currentStatus || "the current"
        } status.`
      );

      return;
    }

    /*
     * Investigation findings are required before
     * resolving or escalating a case.
     */
    if (
      (newStatus === "resolved" ||
        newStatus === "escalated") &&
      !investigationNotes.trim()
    ) {
      setDetailsError(
        newStatus === "escalated"
          ? "Please record why this case requires senior review before escalating it."
          : "Please record the investigation findings before resolving the case."
      );

      return;
    }

    setDetailsLoading(true);
    setDetailsError("");
    setActionStatus("");

    try {
      const payload = {
        status: newStatus,
      };

      /*
       * When investigation starts, automatically record
       * the employee who accepted ownership.
       */
      if (newStatus === "investigating") {
        payload.assigned_to = employeeId;
      }

      /*
       * Resolution notes are persisted through the
       * existing backend field.
       */
      if (
        newStatus === "resolved" ||
        newStatus === "escalated" ||
        newStatus === "closed"
      ) {
        payload.resolution_notes =
          investigationNotes.trim();
      }

      const response = await exceptionApi.update(
        selectedException.case_id,
        payload
      );

      const updatedCase =
        response.data?.exception_case ||
        response.data || {
          ...selectedException,
          status: newStatus,
        };

      setSelectedException(updatedCase);

      setExceptions((current) =>
        current.map((exception) =>
          exception.case_id ===
          selectedException.case_id
            ? {
                ...exception,
                ...updatedCase,
              }
            : exception
        )
      );

      setActionStatus(
        newStatus === "investigating"
          ? `Investigation started. Case assigned to ${employeeId}.`
          : `Case status updated to ${newStatus.replace(
              /_/g,
              " "
            )}.`
      );
    } catch (err) {
      console.error(
        "Exception update failed:",
        err
      );

      if (err.response?.data?.detail) {
        setDetailsError(
          err.response.data.detail
        );
      } else if (err.response?.status === 403) {
        setDetailsError(
          "You are not authorized to update this exception case."
        );
      } else {
        setDetailsError(
          "Unable to update the exception case."
        );
      }
    } finally {
      setDetailsLoading(false);
    }
  };

  /* ============================================================
     LOADING SCREEN
  ============================================================ */

  if (loading) {
    return (
      <LoadingScreen
        message="Loading exception cases..."
      />
    );
  }

  const currentStatus = String(
    selectedException?.status || ""
  ).toLowerCase();

  const selectedPriority = String(
    selectedException?.priority || ""
  ).toLowerCase();

  const selectedReconciliationStatus = String(
    selectedException?.reconciliation_status ||
      "—"
  ).replace(/_/g, " ");

  /* ============================================================
     PAGE
  ============================================================ */

  return (
    <>
      <style>{`
        /* ========================================================
           EXCEPTION PAGE - MODERN FINANCIAL CONTROL UI
        ======================================================== */

        .exceptions-page {
          min-height: 100vh;
        }

        /* ========================================================
           PAGE HEADER
        ======================================================== */

        .exceptions-page-header {
          display: flex;
          align-items: flex-end;
          justify-content: space-between;
          gap: 24px;
          margin-bottom: 28px;
        }

        .exceptions-page-header-content {
          min-width: 0;
        }

        .exceptions-eyebrow {
          margin: 0 0 8px;
          font-size: 11px;
          font-weight: 800;
          letter-spacing: 0.14em;
          color: #64748b;
        }

        .exceptions-page-header h1 {
          margin: 0;
          font-size: 32px;
          line-height: 1.15;
          letter-spacing: -0.025em;
          color: #0f172a;
        }

        .exceptions-page-description {
          max-width: 720px;
          margin: 10px 0 0;
          color: #64748b;
          font-size: 14px;
          line-height: 1.65;
        }

        .exceptions-refresh-button {
          flex-shrink: 0;
          min-height: 42px;
          padding: 0 17px;
          border: 1px solid #d7dee8;
          border-radius: 10px;
          background: #ffffff;
          color: #1e293b;
          font-size: 13px;
          font-weight: 700;
          cursor: pointer;
          transition:
            transform 160ms ease,
            border-color 160ms ease,
            box-shadow 160ms ease;
        }

        .exceptions-refresh-button:hover {
          transform: translateY(-1px);
          border-color: #b9c5d5;
          box-shadow: 0 5px 16px rgba(15, 23, 42, 0.08);
        }

        /* ========================================================
           OVERVIEW CARDS
        ======================================================== */

        .exceptions-overview {
          display: grid;
          grid-template-columns: repeat(5, minmax(0, 1fr));
          gap: 14px;
          margin-bottom: 24px;
        }

        .exceptions-overview-card {
          position: relative;
          overflow: hidden;
          min-height: 124px;
          padding: 18px;
          border: 1px solid #e3e8ef;
          border-radius: 14px;
          background: #ffffff;
          box-shadow: 0 2px 8px rgba(15, 23, 42, 0.035);
        }

        .exceptions-overview-card::after {
          content: "";
          position: absolute;
          left: 0;
          top: 0;
          width: 3px;
          height: 100%;
          background: #dce5ef;
        }

        .exceptions-overview-card span {
          display: block;
          margin-bottom: 10px;
          color: #64748b;
          font-size: 12px;
          font-weight: 700;
        }

        .exceptions-overview-card strong {
          display: block;
          margin-bottom: 5px;
          color: #0f172a;
          font-size: 28px;
          line-height: 1;
          letter-spacing: -0.03em;
        }

        .exceptions-overview-card small {
          color: #94a3b8;
          font-size: 11px;
        }

        /* ========================================================
           ERROR
        ======================================================== */

        .exceptions-error {
          display: flex;
          align-items: center;
          gap: 14px;
          margin-bottom: 20px;
          padding: 14px 16px;
          border: 1px solid #fecaca;
          border-radius: 12px;
          background: #fff7f7;
        }

        .exceptions-error-content {
          display: flex;
          flex: 1;
          flex-direction: column;
          gap: 3px;
        }

        .exceptions-error-content strong {
          color: #991b1b;
          font-size: 13px;
        }

        .exceptions-error-content span {
          color: #b91c1c;
          font-size: 12px;
        }

        .exceptions-error button {
          min-height: 34px;
          padding: 0 13px;
          border: 1px solid #fca5a5;
          border-radius: 8px;
          background: #ffffff;
          color: #991b1b;
          font-size: 12px;
          font-weight: 700;
          cursor: pointer;
        }

        /* ========================================================
           FILTER PANEL
        ======================================================== */

        .exceptions-control-panel {
          margin-bottom: 24px;
          padding: 20px;
          border: 1px solid #e3e8ef;
          border-radius: 16px;
          background: #ffffff;
          box-shadow: 0 2px 10px rgba(15, 23, 42, 0.035);
        }

        .exceptions-filter-heading {
          display: flex;
          align-items: center;
          justify-content: space-between;
          margin-bottom: 18px;
        }

        .exceptions-filter-heading p,
        .exceptions-results-heading p {
          margin: 0 0 5px;
          color: #64748b;
          font-size: 10px;
          font-weight: 800;
          letter-spacing: 0.13em;
        }

        .exceptions-filter-heading h2,
        .exceptions-results-heading h2 {
          margin: 0;
          color: #0f172a;
          font-size: 18px;
          letter-spacing: -0.015em;
        }

        .exceptions-filter-count {
          display: inline-flex;
          align-items: center;
          justify-content: center;
          min-width: 32px;
          height: 30px;
          padding: 0 9px;
          border-radius: 8px;
          background: #f1f5f9;
          color: #334155;
          font-size: 12px;
          font-weight: 800;
        }

        .exceptions-filters {
          display: grid;
          grid-template-columns: minmax(0, 1.7fr) minmax(180px, 0.7fr) minmax(180px, 0.7fr);
          gap: 14px;
        }

        .exceptions-filter-field {
          display: flex;
          flex-direction: column;
          gap: 7px;
        }

        .exceptions-filter-field label {
          color: #475569;
          font-size: 11px;
          font-weight: 700;
        }

        .exceptions-filter-field input,
        .exceptions-filter-field select {
          width: 100%;
          height: 42px;
          padding: 0 12px;
          border: 1px solid #dce3eb;
          border-radius: 9px;
          outline: none;
          background: #f8fafc;
          color: #0f172a;
          font-family: inherit;
          font-size: 13px;
          transition:
            border-color 160ms ease,
            box-shadow 160ms ease,
            background 160ms ease;
        }

        .exceptions-filter-field input:focus,
        .exceptions-filter-field select:focus {
          border-color: #8aa8c7;
          background: #ffffff;
          box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.08);
        }

        .exceptions-status-strip {
          display: flex;
          flex-wrap: wrap;
          gap: 8px;
          margin-top: 16px;
          padding-top: 15px;
          border-top: 1px solid #eef2f6;
        }

        .exceptions-status-filter {
          display: inline-flex;
          align-items: center;
          gap: 8px;
          min-height: 34px;
          padding: 0 10px;
          border: 1px solid #e2e8f0;
          border-radius: 8px;
          background: #ffffff;
          cursor: pointer;
        }

        .exceptions-status-filter:hover {
          border-color: #cbd5e1;
        }

        .exceptions-status-filter.active {
          border-color: #c4d2e2;
          background: #f5f8fb;
        }

        .exceptions-status-filter strong {
          color: #334155;
          font-size: 11px;
        }

        /* ========================================================
           RESULTS
        ======================================================== */

        .exceptions-results-panel {
          padding: 20px;
          border: 1px solid #e3e8ef;
          border-radius: 16px;
          background: #ffffff;
          box-shadow: 0 2px 10px rgba(15, 23, 42, 0.035);
        }

        .exceptions-results-heading {
          display: flex;
          align-items: center;
          justify-content: space-between;
          margin-bottom: 18px;
        }

        .exceptions-list {
          display: flex;
          flex-direction: column;
          gap: 12px;
        }

        .exceptions-empty {
          display: flex;
          align-items: center;
          flex-direction: column;
          padding: 65px 20px;
          text-align: center;
        }

        .exceptions-empty-icon {
          display: flex;
          align-items: center;
          justify-content: center;
          width: 48px;
          height: 48px;
          margin-bottom: 14px;
          border-radius: 50%;
          background: #f1f5f9;
          color: #64748b;
          font-size: 20px;
          font-weight: 800;
        }

        .exceptions-empty h3 {
          margin: 0 0 7px;
          color: #1e293b;
          font-size: 15px;
        }

        .exceptions-empty p {
          margin: 0;
          color: #94a3b8;
          font-size: 12px;
        }

        /* ========================================================
           MODAL BACKDROP
        ======================================================== */

        .exception-modern-backdrop {
          position: fixed;
          z-index: 9999;
          inset: 0;
          display: flex;
          align-items: center;
          justify-content: center;
          padding: 28px;
          background: rgba(15, 23, 42, 0.60);
          backdrop-filter: blur(8px);
          -webkit-backdrop-filter: blur(8px);
          animation: exceptionBackdropIn 160ms ease-out;
        }

        @keyframes exceptionBackdropIn {
          from {
            opacity: 0;
          }

          to {
            opacity: 1;
          }
        }

        /* ========================================================
           MODAL
        ======================================================== */

        .exception-modern-modal {
          display: flex;
          flex-direction: column;
          width: min(900px, 100%);
          max-height: calc(100vh - 56px);
          overflow: hidden;
          border: 1px solid rgba(226, 232, 240, 0.95);
          border-radius: 18px;
          background: #ffffff;
          box-shadow:
            0 30px 80px rgba(15, 23, 42, 0.24),
            0 8px 25px rgba(15, 23, 42, 0.10);
          animation: exceptionModalIn 180ms ease-out;
        }

        @keyframes exceptionModalIn {
          from {
            opacity: 0;
            transform: translateY(10px) scale(0.985);
          }

          to {
            opacity: 1;
            transform: translateY(0) scale(1);
          }
        }

        /* ========================================================
           MODAL HEADER
        ======================================================== */

        .exception-modern-header {
          display: flex;
          align-items: flex-start;
          justify-content: space-between;
          gap: 20px;
          padding: 24px 26px 21px;
          border-bottom: 1px solid #e8edf3;
          background: #ffffff;
        }

        .exception-modern-header-content {
          min-width: 0;
          flex: 1;
        }

        .exception-modern-title-row {
          display: flex;
          align-items: center;
          flex-wrap: wrap;
          gap: 9px;
          margin-bottom: 9px;
        }

        .exception-case-label {
          display: inline-flex;
          align-items: center;
          gap: 7px;
          color: #475569;
          font-size: 10px;
          font-weight: 800;
          letter-spacing: 0.12em;
        }

        .exception-case-symbol {
          display: inline-flex;
          align-items: center;
          justify-content: center;
          width: 21px;
          height: 21px;
          border-radius: 6px;
          background: #eef2f7;
          color: #334155;
          font-size: 12px;
          font-weight: 900;
        }

        .exception-modern-header h2 {
          overflow-wrap: anywhere;
          margin: 0;
          color: #0f172a;
          font-size: 25px;
          line-height: 1.15;
          letter-spacing: -0.025em;
        }

        .exception-case-heading {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
}

.exception-case-priority {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 24px;
  padding: 0 9px;
  border: 1px solid #dbe4ee;
  border-radius: 7px;
  background: #f8fafc;
  color: #475569;
  font-size: 10px;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

        .exception-modern-reason {
          max-width: 680px;
          margin: 7px 0 0;
          color: #64748b;
          font-size: 12px;
          line-height: 1.5;
        }

        .exception-modal-close {
          display: flex;
          flex-shrink: 0;
          align-items: center;
          justify-content: center;
          width: 38px;
          height: 38px;
          border: 1px solid #e2e8f0;
          border-radius: 10px;
          background: #f8fafc;
          color: #475569;
          font-size: 22px;
          line-height: 1;
          cursor: pointer;
          transition:
            background 160ms ease,
            border-color 160ms ease,
            transform 160ms ease;
        }

        .exception-modal-close:hover {
          transform: translateY(-1px);
          border-color: #cbd5e1;
          background: #f1f5f9;
        }

        /* ========================================================
           MODAL BODY
        ======================================================== */

        .exception-modern-body {
          overflow-y: auto;
          padding: 22px 26px 26px;
        }

        .exception-modern-body::-webkit-scrollbar {
          width: 7px;
        }

        .exception-modern-body::-webkit-scrollbar-track {
          background: transparent;
        }

        .exception-modern-body::-webkit-scrollbar-thumb {
          border-radius: 10px;
          background: #cbd5e1;
        }

        /* ========================================================
           ALERTS
        ======================================================== */

        .exception-loading-bar {
          margin-bottom: 16px;
          padding: 10px 12px;
          border-radius: 9px;
          background: #f8fafc;
          color: #64748b;
          font-size: 11px;
          font-weight: 700;
        }

        .exception-detail-error {
          display: flex;
          flex-direction: column;
          gap: 3px;
          margin-bottom: 16px;
          padding: 12px 14px;
          border: 1px solid #fecaca;
          border-radius: 10px;
          background: #fff7f7;
        }

        .exception-detail-error strong {
          color: #991b1b;
          font-size: 12px;
        }

        .exception-detail-error span {
          color: #b91c1c;
          font-size: 11px;
          line-height: 1.45;
        }

        .exception-success-message {
          margin-bottom: 16px;
          padding: 11px 13px;
          border: 1px solid #bbf7d0;
          border-radius: 10px;
          background: #f0fdf4;
          color: #166534;
          font-size: 11px;
          font-weight: 700;
        }

        /* ========================================================
           STATUS BAR
        ======================================================== */

        .exception-current-status {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 15px;
          margin-bottom: 21px;
          padding-bottom: 17px;
          border-bottom: 1px solid #e8edf3;
        }

        .exception-current-status-label {
          color: #64748b;
          font-size: 11px;
          font-weight: 700;
        }

        /* ========================================================
           SECTION LABEL
        ======================================================== */

        .exception-section-label {
          margin: 0 0 11px;
          color: #64748b;
          font-size: 10px;
          font-weight: 800;
          letter-spacing: 0.13em;
        }

        /* ========================================================
           CASE OVERVIEW
        ======================================================== */

        .exception-overview-section {
          margin-bottom: 25px;
        }

        .exception-info-grid {
          display: grid;
          grid-template-columns: repeat(3, minmax(0, 1fr));
          gap: 10px;
        }

        .exception-info-card-modern {
          min-width: 0;
          min-height: 78px;
          padding: 14px;
          border: 1px solid #e5eaf0;
          border-radius: 11px;
          background: #f8fafc;
        }

        .exception-info-card-modern span {
          display: block;
          margin-bottom: 7px;
          color: #94a3b8;
          font-size: 10px;
          font-weight: 700;
        }

        .exception-info-card-modern strong {
          display: block;
          overflow-wrap: anywhere;
          color: #1e293b;
          font-size: 12px;
          line-height: 1.4;
          text-transform: none;
        }

        .exception-info-card-modern.priority-critical strong {
          color: #b91c1c;
        }

        .exception-info-card-modern.priority-high strong {
          color: #c2410c;
        }

        /* ========================================================
           INVESTIGATION WORKSPACE
        ======================================================== */

        .exception-investigation {
          margin-top: 25px;
          padding: 18px;
          border: 1px solid #dce6f0;
          border-radius: 14px;
          background: #f8fafc;
        }

        .exception-investigation-header {
          display: flex;
          align-items: flex-start;
          justify-content: space-between;
          gap: 15px;
          margin-bottom: 16px;
        }

        .exception-investigation-header h3 {
          margin: 0;
          color: #0f172a;
          font-size: 16px;
          letter-spacing: -0.015em;
        }

        .exception-investigation-owner {
          display: inline-flex;
          align-items: center;
          min-height: 28px;
          padding: 0 9px;
          border: 1px solid #dbe4ee;
          border-radius: 7px;
          background: #ffffff;
          color: #475569;
          font-size: 10px;
          font-weight: 800;
        }

        .exception-evidence-grid {
          display: grid;
          grid-template-columns: repeat(3, minmax(0, 1fr));
          gap: 9px;
          margin-bottom: 13px;
        }

        .exception-evidence-item {
          padding: 11px 12px;
          border: 1px solid #e2e8f0;
          border-radius: 9px;
          background: #ffffff;
        }

        .exception-evidence-item span {
          display: block;
          margin-bottom: 5px;
          color: #94a3b8;
          font-size: 9px;
          font-weight: 700;
          text-transform: uppercase;
          letter-spacing: 0.05em;
        }

        .exception-evidence-item strong {
          display: block;
          overflow-wrap: anywhere;
          color: #334155;
          font-size: 11px;
          line-height: 1.35;
        }

        .exception-guidance {
          margin-bottom: 15px;
          padding: 13px 14px;
          border-left: 3px solid #94a3b8;
          border-radius: 7px;
          background: #ffffff;
        }

        .exception-guidance strong {
          display: block;
          margin-bottom: 5px;
          color: #334155;
          font-size: 11px;
        }

        .exception-guidance p {
          margin: 0;
          color: #64748b;
          font-size: 11px;
          line-height: 1.55;
        }

        .exception-notes-field {
          display: flex;
          flex-direction: column;
        }

        .exception-notes-field label {
          margin-bottom: 7px;
          color: #334155;
          font-size: 11px;
          font-weight: 800;
        }

        .exception-notes-field textarea {
          width: 100%;
          min-height: 132px;
          resize: vertical;
          padding: 12px;
          border: 1px solid #d8e0e9;
          border-radius: 9px;
          outline: none;
          background: #ffffff;
          color: #1e293b;
          font-family: inherit;
          font-size: 12px;
          line-height: 1.55;
          box-sizing: border-box;
        }

        .exception-notes-field textarea:focus {
          border-color: #8aa8c7;
          box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.07);
        }

        .exception-notes-field textarea:disabled {
          opacity: 0.65;
          cursor: not-allowed;
        }

        .exception-notes-field small {
          margin-top: 6px;
          color: #94a3b8;
          font-size: 10px;
        }

        /* ========================================================
           ESCALATED / RESOLVED / CLOSED PANELS
        ======================================================== */

        .exception-state-panel {
          margin-top: 25px;
          padding: 19px;
          border: 1px solid #e5eaf0;
          border-radius: 14px;
          background: #f8fafc;
        }

        .exception-state-panel.escalated {
          border-color: #fed7aa;
          background: #fffaf5;
        }

        .exception-state-panel.closed {
          border-color: #dbe4ee;
          background: #f8fafc;
        }

        .exception-state-panel h3 {
          margin: 0 0 8px;
          color: #0f172a;
          font-size: 16px;
          letter-spacing: -0.015em;
        }

        .exception-state-panel > p {
          margin: 0;
          color: #64748b;
          font-size: 12px;
          line-height: 1.6;
        }

        .exception-findings {
          margin-top: 16px;
          padding: 13px 14px;
          border: 1px solid #e5e7eb;
          border-radius: 9px;
          background: #ffffff;
        }

        .exception-findings strong {
          display: block;
          margin-bottom: 6px;
          color: #334155;
          font-size: 11px;
        }

        .exception-findings p {
          margin: 0;
          color: #475569;
          font-size: 12px;
          line-height: 1.55;
          white-space: pre-wrap;
        }

        .exception-owner-row {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 12px;
          margin-top: 14px;
          padding-top: 14px;
          border-top: 1px solid #eceff3;
        }

        .exception-owner-row span {
          color: #94a3b8;
          font-size: 10px;
          font-weight: 700;
        }

        .exception-owner-row strong {
          color: #334155;
          font-size: 11px;
        }

        /* ========================================================
           ACTION FOOTER
        ======================================================== */

        .exception-action-footer {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 18px;
          margin-top: 25px;
          padding-top: 18px;
          border-top: 1px solid #e8edf3;
        }

        .exception-action-footer .exception-section-label {
          margin: 0;
        }

        .exception-action-buttons {
          display: flex;
          align-items: center;
          justify-content: flex-end;
          flex-wrap: wrap;
          gap: 9px;
        }

        .exception-action-button {
          min-height: 38px;
          padding: 0 15px;
          border: 1px solid #d8e0e9;
          border-radius: 9px;
          background: #ffffff;
          color: #334155;
          font-family: inherit;
          font-size: 11px;
          font-weight: 800;
          cursor: pointer;
          transition:
            transform 160ms ease,
            box-shadow 160ms ease,
            border-color 160ms ease;
        }

        .exception-action-button:hover:not(:disabled) {
          transform: translateY(-1px);
          box-shadow: 0 5px 14px rgba(15, 23, 42, 0.08);
        }

        .exception-action-button.primary {
          border-color: #17365d;
          background: #17365d;
          color: #ffffff;
        }

        .exception-action-button.primary:hover:not(:disabled) {
          border-color: #102c4d;
          background: #102c4d;
        }

        .exception-action-button.warning {
          border-color: #fed7aa;
          background: #fff7ed;
          color: #c2410c;
        }

        .exception-action-button.warning:hover:not(:disabled) {
          border-color: #fdba74;
        }

        .exception-action-button.success {
          border-color: #bbf7d0;
          background: #f0fdf4;
          color: #166534;
        }

        .exception-action-button.success:hover:not(:disabled) {
          border-color: #86efac;
        }

        .exception-action-button:disabled {
          opacity: 0.48;
          cursor: not-allowed;
          transform: none;
          box-shadow: none;
        }

        .exception-closed-label {
          display: inline-flex;
          align-items: center;
          gap: 7px;
          min-height: 38px;
          padding: 0 13px;
          border: 1px solid #bbf7d0;
          border-radius: 9px;
          background: #f0fdf4;
          color: #166534;
          font-size: 11px;
          font-weight: 800;
        }

        /* ========================================================
           RESPONSIVE
        ======================================================== */

        @media (max-width: 1100px) {
          .exceptions-overview {
            grid-template-columns: repeat(3, minmax(0, 1fr));
          }

          .exceptions-filters {
            grid-template-columns: 1fr 1fr;
          }

          .exceptions-filter-field:first-child {
            grid-column: 1 / -1;
          }
        }

        @media (max-width: 760px) {
          .exceptions-page-header {
            align-items: flex-start;
            flex-direction: column;
          }

          .exceptions-overview {
            grid-template-columns: repeat(2, minmax(0, 1fr));
          }

          .exceptions-filters {
            grid-template-columns: 1fr;
          }

          .exceptions-filter-field:first-child {
            grid-column: auto;
          }

          .exception-modern-backdrop {
            align-items: flex-end;
            padding: 10px;
          }

          .exception-modern-modal {
            max-height: calc(100vh - 20px);
            border-radius: 16px;
          }

          .exception-modern-header {
            padding: 18px;
          }

          .exception-modern-body {
            padding: 18px;
          }

          .exception-info-grid,
          .exception-evidence-grid {
            grid-template-columns: 1fr;
          }

          .exception-action-footer {
            align-items: stretch;
            flex-direction: column;
          }

          .exception-action-buttons {
            justify-content: stretch;
          }

          .exception-action-button,
          .exception-closed-label {
            flex: 1;
            justify-content: center;
          }
        }

        @media (max-width: 480px) {
          .exceptions-overview {
            grid-template-columns: 1fr;
          }

          .exceptions-control-panel,
          .exceptions-results-panel {
            padding: 15px;
          }

          .exception-modern-title-row {
            align-items: flex-start;
            flex-direction: column;
          }

          .exception-modern-header h2 {
            font-size: 20px;
          }
        }
      `}</style>

      <div className="application-shell exceptions-page">
        <Navbar />

        <main className="application-main">

          {/* ======================================================
              PAGE HEADER
          ====================================================== */}

          <header className="exceptions-page-header">
            <div className="exceptions-page-header-content">
              <p className="exceptions-eyebrow">
                EXCEPTION MANAGEMENT
              </p>

              <h1>Exception Cases</h1>

              <p className="exceptions-page-description">
                Review reconciliation exceptions,
                investigate financial mismatches, and
                manage cases requiring human attention.
              </p>
            </div>

            <button
              type="button"
              className="exceptions-refresh-button"
              onClick={loadExceptions}
            >
              ↻&nbsp;&nbsp;Refresh cases
            </button>
          </header>

          {/* ======================================================
              OVERVIEW
          ====================================================== */}

          <section className="exceptions-overview">

            <div className="exceptions-overview-card">
              <span>ALL CASES</span>
              <strong>{exceptions.length}</strong>
              <small>Total stored exceptions</small>
            </div>

            <div className="exceptions-overview-card">
              <span>OPEN</span>
              <strong>{openCount}</strong>
              <small>Awaiting investigation</small>
            </div>

            <div className="exceptions-overview-card">
              <span>INVESTIGATING</span>
              <strong>{investigatingCount}</strong>
              <small>Active employee review</small>
            </div>

            <div className="exceptions-overview-card">
              <span>CRITICAL</span>
              <strong>{criticalCount}</strong>
              <small>Highest priority cases</small>
            </div>

            <div className="exceptions-overview-card">
              <span>HUMAN REVIEW</span>
              <strong>{humanReviewCount}</strong>
              <small>Requires employee action</small>
            </div>

          </section>

          {/* ======================================================
              ERROR
          ====================================================== */}

          {error && (
            <div className="exceptions-error">
              <div className="exceptions-error-content">
                <strong>
                  Unable to load exception cases
                </strong>

                <span>{error}</span>
              </div>

              <button
                type="button"
                onClick={loadExceptions}
              >
                Retry
              </button>
            </div>
          )}

          {/* ======================================================
              FILTER PANEL
          ====================================================== */}

          <section className="exceptions-control-panel">

            <div className="exceptions-filter-heading">
              <div>
                <p>CASE FILTERS</p>
                <h2>Find an exception</h2>
              </div>

              <span className="exceptions-filter-count">
                {filteredExceptions.length}
              </span>
            </div>

            <div className="exceptions-filters">

              <div className="exceptions-filter-field">
                <label htmlFor="exception-search">
                  Search
                </label>

                <input
                  id="exception-search"
                  type="search"
                  value={search}
                  onChange={(event) =>
                    setSearch(event.target.value)
                  }
                  placeholder="Case ID, transaction, reason..."
                />
              </div>

              <div className="exceptions-filter-field">
                <label htmlFor="status-filter">
                  Status
                </label>

                <select
                  id="status-filter"
                  value={statusFilter}
                  onChange={(event) =>
                    setStatusFilter(event.target.value)
                  }
                >
                  <option value="all">
                    All statuses
                  </option>

                  <option value="open">
                    Open
                  </option>

                  <option value="assigned">
                    Assigned
                  </option>

                  <option value="investigating">
                    Investigating
                  </option>

                  <option value="escalated">
                    Escalated
                  </option>

                  <option value="resolved">
                    Resolved
                  </option>

                  <option value="closed">
                    Closed
                  </option>
                </select>
              </div>

              <div className="exceptions-filter-field">
                <label htmlFor="priority-filter">
                  Priority
                </label>

                <select
                  id="priority-filter"
                  value={priorityFilter}
                  onChange={(event) =>
                    setPriorityFilter(event.target.value)
                  }
                >
                  <option value="all">
                    All priorities
                  </option>

                  <option value="critical">
                    Critical
                  </option>

                  <option value="high">
                    High
                  </option>

                  <option value="medium">
                    Medium
                  </option>

                  <option value="low">
                    Low
                  </option>
                </select>
              </div>

            </div>

            <div className="exceptions-status-strip">
              {Object.entries(statusCounts).map(
                ([status, count]) => (
                  <button
                    type="button"
                    key={status}
                    className={
                      statusFilter === status
                        ? "exceptions-status-filter active"
                        : "exceptions-status-filter"
                    }
                    onClick={() =>
                      setStatusFilter(status)
                    }
                  >
                    <StatusBadge status={status} />
                    <strong>{count}</strong>
                  </button>
                )
              )}
            </div>

          </section>

          {/* ======================================================
              CASE QUEUE
          ====================================================== */}

          <section className="exceptions-results-panel">

            <div className="exceptions-results-heading">
              <div>
                <p>CASE QUEUE</p>

                <h2>
                  {filteredExceptions.length === 1
                    ? "1 exception case"
                    : `${filteredExceptions.length} exception cases`}
                </h2>
              </div>
            </div>

            {filteredExceptions.length === 0 ? (
              <div className="exceptions-empty">

                <div className="exceptions-empty-icon">
                  ✓
                </div>

                <h3>
                  No matching exception cases
                </h3>

                <p>
                  Try changing the search or filter
                  criteria.
                </p>

              </div>
            ) : (
              <div className="exceptions-list">
                {filteredExceptions.map(
                  (exception) => (
                    <ExceptionCard
                      key={exception.case_id}
                      exception={exception}
                      onOpen={handleOpenException}
                    />
                  )
                )}
              </div>
            )}

          </section>

        </main>

        {/* ========================================================
            MODERN CASE DETAILS MODAL
        ======================================================== */}

        {selectedException && (
          <div
            className="exception-modern-backdrop"
            onMouseDown={handleCloseDetails}
          >

            <section
              className="exception-modern-modal"
              onMouseDown={(event) =>
                event.stopPropagation()
              }
              aria-modal="true"
              role="dialog"
              aria-labelledby="exception-modal-title"
            >

              {/* ==================================================
                  HEADER
              ================================================== */}

              <header className="exception-modern-header">
  <div className="exception-modern-header-content">

    <div className="exception-modern-title-row">

      <span className="exception-case-label">
        <span className="exception-case-symbol">
          !
        </span>

        EXCEPTION CASE
      </span>

      <StatusBadge
        status={selectedException.status}
      />

    </div>

    <div className="exception-case-heading">
      <h2 id="exception-modal-title">
        {selectedException.case_id}
      </h2>

      <span className="exception-case-priority">
        {selectedException.priority || "NORMAL"}
      </span>
    </div>

    <p className="exception-modern-reason">
      {selectedException.reason ||
        "Reconciliation exception requiring operational review."}
    </p>

  </div>

  <button
    type="button"
    className="exception-modal-close"
    onClick={handleCloseDetails}
    aria-label="Close case details"
  >
    ×
  </button>
</header>

              {/* ==================================================
                  BODY
              ================================================== */}

              <div className="exception-modern-body">

                {detailsLoading && (
                  <div className="exception-loading-bar">
                    Updating case information...
                  </div>
                )}

                {detailsError && (
                  <div className="exception-detail-error">
                    <strong>
                      Unable to update case
                    </strong>

                    <span>
                      {detailsError}
                    </span>
                  </div>
                )}

                {actionStatus && (
                  <div className="exception-success-message">
                    ✓&nbsp;&nbsp;{actionStatus}
                  </div>
                )}

                {/* ==================================================
                    CURRENT STATUS
                ================================================== */}

                <div className="exception-current-status">

                  <span className="exception-current-status-label">
                    Current case status
                  </span>

                  <StatusBadge
                    status={
                      selectedException.status
                    }
                  />

                </div>

                {/* ==================================================
                    CASE OVERVIEW
                ================================================== */}

                <section className="exception-overview-section">

                  <p className="exception-section-label">
                    CASE OVERVIEW
                  </p>

                  <div className="exception-info-grid">

                    <div className="exception-info-card-modern">
                      <span>
                        TRANSACTION ID
                      </span>

                      <strong>
                        {selectedException.transaction_id ||
                          "—"}
                      </strong>
                    </div>

                    <div
                      className={
                        selectedPriority === "critical"
                          ? "exception-info-card-modern priority-critical"
                          : selectedPriority === "high"
                          ? "exception-info-card-modern priority-high"
                          : "exception-info-card-modern"
                      }
                    >
                      <span>
                        PRIORITY
                      </span>

                      <strong>
                        {selectedException.priority ||
                          "—"}
                      </strong>
                    </div>

                    <div className="exception-info-card-modern">
                      <span>
                        ASSIGNED TO
                      </span>

                      <strong>
                        {selectedException.assigned_to ||
                          "Unassigned"}
                      </strong>
                    </div>

                    <div className="exception-info-card-modern">
                      <span>
                        RECONCILIATION STATUS
                      </span>

                      <strong>
                        {selectedReconciliationStatus}
                      </strong>
                    </div>

                    <div className="exception-info-card-modern">
                      <span>
                        HUMAN REVIEW
                      </span>

                      <strong>
                        {selectedException.requires_human_review
                          ? "Required"
                          : "Not required"}
                      </strong>
                    </div>

                    <div className="exception-info-card-modern">
                      <span>
                        CREATED
                      </span>

                      <strong>
                        {selectedException.created_at
                          ? new Date(
                              selectedException.created_at
                            ).toLocaleString("en-IN")
                          : "—"}
                      </strong>
                    </div>

                  </div>

                </section>

                {/* ==================================================
                    INVESTIGATION
                ================================================== */}

                {currentStatus ===
                  "investigating" && (
                  <section className="exception-investigation">

                    <div className="exception-investigation-header">

                      <div>
                        <p className="exception-section-label">
                          ACTIVE INVESTIGATION
                        </p>

                        <h3>
                          Investigate this exception
                        </h3>
                      </div>

                      <span className="exception-investigation-owner">
                        Owner:&nbsp;
                        {selectedException.assigned_to ||
                          employeeId}
                      </span>

                    </div>

                    <div className="exception-evidence-grid">

                      <div className="exception-evidence-item">
                        <span>
                          Detected issue
                        </span>

                        <strong>
                          {selectedReconciliationStatus}
                        </strong>
                      </div>

                      <div className="exception-evidence-item">
                        <span>
                          Transaction
                        </span>

                        <strong>
                          {selectedException.transaction_id ||
                            "—"}
                        </strong>
                      </div>

                      <div className="exception-evidence-item">
                        <span>
                          Priority
                        </span>

                        <strong>
                          {selectedException.priority ||
                            "—"}
                        </strong>
                      </div>

                    </div>

                    <div className="exception-guidance">

                      <strong>
                        What should you investigate?
                      </strong>

                      <p>
                        Review the transaction,
                        settlement information,
                        reference records, amounts,
                        timestamps, and related
                        operational evidence. Record
                        what you discovered before
                        resolving the case.
                      </p>

                    </div>

                    <div className="exception-notes-field">

                      <label htmlFor="investigation-notes">
                        Investigation findings
                      </label>

                      <textarea
                        id="investigation-notes"
                        value={investigationNotes}
                        onChange={(event) =>
                          setInvestigationNotes(
                            event.target.value
                          )
                        }
                        placeholder="Describe what you checked, what you found, and why the exception can or cannot be resolved..."
                        rows={6}
                        disabled={detailsLoading}
                      />

                      <small>
                        These findings become part
                        of the case resolution record.
                      </small>

                    </div>

                  </section>
                )}

                {/* ==================================================
                    RESOLVED
                ================================================== */}

                {currentStatus === "resolved" && (
                  <section className="exception-state-panel">

                    <p className="exception-section-label">
                      INVESTIGATION COMPLETED
                    </p>

                    <h3>
                      Resolution findings
                    </h3>

                    <p>
                      {selectedException.resolution_notes ||
                        "No resolution notes recorded."}
                    </p>

                  </section>
                )}

                {/* ==================================================
                    ESCALATED
                ================================================== */}

                {currentStatus === "escalated" && (
                  <section className="exception-state-panel escalated">

                    <p className="exception-section-label">
                      SENIOR REVIEW REQUIRED
                    </p>

                    <h3>
                      Case escalated for additional
                      review
                    </h3>

                    <p>
                      This case could not be safely
                      resolved during the current
                      investigation and has been
                      escalated for senior reviewer
                      attention.
                    </p>

                    {selectedException.resolution_notes && (
                      <div className="exception-findings">

                        <strong>
                          Investigator findings
                        </strong>

                        <p>
                          {
                            selectedException.resolution_notes
                          }
                        </p>

                      </div>
                    )}

                    <div className="exception-owner-row">

                      <span>
                        CURRENT OWNER
                      </span>

                      <strong>
                        {selectedException.assigned_to ||
                          "Senior review queue"}
                      </strong>

                    </div>

                  </section>
                )}

                {/* ==================================================
                    CLOSED
                ================================================== */}

                {currentStatus === "closed" && (
                  <section className="exception-state-panel closed">

                    <p className="exception-section-label">
                      CASE CLOSED
                    </p>

                    <h3>
                      Investigation record preserved
                    </h3>

                    <p>
                      This case is closed and is now
                      read-only. Its reconciliation
                      facts and investigation history
                      should not be altered.
                    </p>

                    {selectedException.resolution_notes && (
                      <div className="exception-findings">

                        <strong>
                          Resolution notes
                        </strong>

                        <p>
                          {
                            selectedException.resolution_notes
                          }
                        </p>

                      </div>
                    )}

                  </section>
                )}

                {/* ==================================================
                    CASE ACTIONS
                ================================================== */}

                <footer className="exception-action-footer">

                  <p className="exception-section-label">
                    CASE ACTIONS
                  </p>

                  <div className="exception-action-buttons">

                    {/* OPEN → INVESTIGATING */}

                    {currentStatus === "open" && (
                      <button
                        type="button"
                        className="exception-action-button primary"
                        onClick={() =>
                          handleUpdateStatus(
                            "investigating"
                          )
                        }
                        disabled={detailsLoading}
                      >
                        Start investigation
                      </button>
                    )}

                    {/* INVESTIGATING → ESCALATED / RESOLVED */}

                    {currentStatus ===
                      "investigating" && (
                      <>
                        <button
                          type="button"
                          className="exception-action-button warning"
                          onClick={() =>
                            handleUpdateStatus(
                              "escalated"
                            )
                          }
                          disabled={
                            detailsLoading ||
                            !investigationNotes.trim()
                          }
                        >
                          Escalate case
                        </button>

                        <button
                          type="button"
                          className="exception-action-button success"
                          onClick={() =>
                            handleUpdateStatus(
                              "resolved"
                            )
                          }
                          disabled={
                            detailsLoading ||
                            !investigationNotes.trim()
                          }
                        >
                          Resolve case
                        </button>
                      </>
                    )}

                    {/* RESOLVED → CLOSED */}

                    {currentStatus === "resolved" && (
                      <button
                        type="button"
                        className="exception-action-button primary"
                        onClick={() =>
                          handleUpdateStatus(
                            "closed"
                          )
                        }
                        disabled={detailsLoading}
                      >
                        Close case
                      </button>
                    )}

                    {/* CLOSED */}

                    {currentStatus === "closed" && (
                      <span className="exception-closed-label">
                        ✓&nbsp;&nbsp;Case closed
                      </span>
                    )}

                  </div>

                </footer>

              </div>

            </section>

          </div>
        )}

      </div>
    </>
  );
}

export default Exceptions;