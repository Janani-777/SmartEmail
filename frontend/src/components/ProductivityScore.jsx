import { RadialBarChart, RadialBar, PolarAngleAxis } from "recharts"

export default function ProductivityScore() {
  const data = [{ name: "score", value: 82 }]

  return (
    <div className="bg-slate-800 rounded-2xl p-6 shadow-lg flex flex-col items-center">
      <h2 className="text-lg text-slate-400 mb-4">
        Productivity Score
      </h2>

      <RadialBarChart
        width={200}
        height={200}
        cx="50%"
        cy="50%"
        innerRadius="70%"
        outerRadius="100%"
        barSize={15}
        data={data}
        startAngle={90}
        endAngle={-270}
      >
        <PolarAngleAxis
          type="number"
          domain={[0, 100]}
          angleAxisId={0}
          tick={false}
        />
        <RadialBar
          background
          dataKey="value"
          cornerRadius={10}
          fill="#22c55e"
        />
      </RadialBarChart>

      <div className="text-4xl font-bold text-green-400 -mt-28">
        82
      </div>

      <p className="text-sm text-slate-500 mt-6">
        You're performing well 🚀
      </p>
    </div>
  )
}
