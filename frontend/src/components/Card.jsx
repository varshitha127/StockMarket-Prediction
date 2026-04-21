export default function Card({ title, value, subtitle }) {
  return (
    <div className="stat-card">
      <div className="stat-card-title">{title}</div>
      <div className="stat-card-value">{value}</div>
      {subtitle ? <div className="stat-card-sub">{subtitle}</div> : null}
    </div>
  );
}
