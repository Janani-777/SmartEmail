import { PieChart, Pie, Cell, Tooltip, Legend } from "recharts"

const COLORS = ["#22c55e", "#3b82f6", "#facc15", "#ef4444", "#a855f7", "#14b8a6"]

export default function CategoryChart({ categories }) {

  const chartData = Object.entries(categories || {}).map(([key, value]) => ({
    name: key,
    value: value
  }))

  if (chartData.length === 0) {
    return (
      <div className="bg-slate-800 p-6 rounded-2xl text-slate-400 mb-8">
        No categorized emails found.
      </div>
    )
  }

  return (
    <div className="bg-slate-800 p-6 rounded-2xl shadow-lg mb-8">
      <h2 className="text-xl font-semibold mb-4">
        📊 Email Category Distribution
      </h2>

      <PieChart width={400} height={300}>
        <Pie
          data={chartData}
          cx="50%"
          cy="50%"
          outerRadius={100}
          dataKey="value"
          label
        >
          {chartData.map((entry, index) => (
            <Cell key={index} fill={COLORS[index % COLORS.length]} />
          ))}
        </Pie>
        <Tooltip />
        <Legend />
      </PieChart>
    </div>
  )
}
