function StatusBadge({ status }) {
  const normalizedStatus = String(status || "")
    .toLowerCase()
    .replace(/_/g, " ");

  const statusClass = String(status || "")
    .toLowerCase()
    .replace(/_/g, "-");

  return (
    <span className={`status-badge status-${statusClass}`}>
      <span className="status-dot" />
      {normalizedStatus || "unknown"}
    </span>
  );
}

export default StatusBadge;