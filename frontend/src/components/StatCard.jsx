import AnimatedCounter from "./AnimatedCounter";

function StatCard({
  label,
  value,
  suffix = "",
  prefix = "",
  icon,
  description,
}) {
  return (
    <article className="stat-card">
      <div className="stat-card-top">
        <div className="stat-icon">
          {icon}
        </div>

        <span className="stat-label">
          {label}
        </span>
      </div>

      <div className="stat-value">
        <AnimatedCounter
          value={value}
          suffix={suffix}
          prefix={prefix}
        />
      </div>

      {description && (
        <p className="stat-description">
          {description}
        </p>
      )}
    </article>
  );
}

export default StatCard;