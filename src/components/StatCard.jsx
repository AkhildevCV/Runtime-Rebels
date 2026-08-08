export default function StatCard({ title, value, colorClass = "text-white", icon: Icon }) {
  return (
    <div className="bg-[var(--card-bg)] border border-[var(--border)] rounded-2xl p-5">
      <div className="flex items-center justify-between mb-3">
        <p className="text-[var(--text-secondary)] text-xs uppercase tracking-wide">
          {title}
        </p>
        {Icon && <Icon size={16} className={colorClass} />}
      </div>
      <p className={`text-2xl font-semibold ${colorClass}`}>{value}</p>
    </div>
  );
}
