import StatusBadge from "./StatusBadge";

function ExceptionCard({
  exception,
  onOpen,
}) {
  if (!exception) {
    return null;
  }

  return (
    <article className="exception-card">
      <div className="exception-card-header">
        <div>
          <span className="exception-case-id">
            {exception.case_id}
          </span>

          <h3>
            {exception.reason || "Exception case"}
          </h3>
        </div>

        <StatusBadge status={exception.status} />
      </div>

      <div className="exception-card-details">
        <div>
          <span>Transaction</span>
          <strong>{exception.transaction_id}</strong>
        </div>

        <div>
          <span>Priority</span>
          <strong>{exception.priority}</strong>
        </div>

        <div>
          <span>Reconciliation</span>
          <strong>
            {String(
              exception.reconciliation_status || "",
            ).replace(/_/g, " ")}
          </strong>
        </div>

        <div>
          <span>Assigned to</span>
          <strong>
            {exception.assigned_to || "Unassigned"}
          </strong>
        </div>
      </div>

      <div className="exception-card-footer">
        <span>
          {exception.requires_human_review
            ? "Human review required"
            : "Automated review"}
        </span>

        {onOpen && (
          <button
            type="button"
            className="exception-open-button"
            onClick={() => onOpen(exception)}
          >
            View case
          </button>
        )}
      </div>
    </article>
  );
}

export default ExceptionCard;