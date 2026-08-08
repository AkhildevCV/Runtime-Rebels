import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip, Legend } from "recharts";

const data = [
  { name: "Critical", value: 4, color: "#ef4444" },
  { name: "High", value: 7, color: "#facc15" },
  { name: "Medium", value: 12, color: "#06b6d4" },
  { name: "Low", value: 21, color: "#22c55e" },
];

export default function RiskOverview() {
  return (
    <div className="bg-[var(--card-bg)] border border-[var(--border)] rounded-2xl p-6">
      <h2 className="text-lg font-semibold mb-4">Risk Overview</h2>

      <div className="h-64">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={data}
              dataKey="value"
              nameKey="name"
              innerRadius={60}
              outerRadius={90}
              paddingAngle={3}
            >
              {data.map((entry) => (
                <Cell key={entry.name} fill={entry.color} stroke="none" />
              ))}
            </Pie>
            <Tooltip
              contentStyle={{
                background: "var(--bg-secondary)",
                border: "1px solid var(--border)",
                borderRadius: 12,
                fontSize: 12,
              }}
            />
            <Legend
              verticalAlign="bottom"
              height={24}
              formatter={(value) => (
                <span className="text-[var(--text-secondary)] text-xs">{value}</span>
              )}
            />
          </PieChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
