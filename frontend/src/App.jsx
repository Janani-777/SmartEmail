import { useEffect, useState } from "react"
import CategoryChart from "./components/CategoryChart"

export default function App() {

  const [data, setData] = useState(null)
  const [days, setDays] = useState(10)

  useEffect(() => {
    fetch(`http://127.0.0.1:8000/dashboard?days=${days}`)
      .then(res => res.json())
      .then(data => setData(data))
  }, [days])

  if (!data) {
    return (
      <div className="min-h-screen bg-slate-900 flex items-center justify-center text-white">
        Loading Email Intelligence...
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-slate-900 text-white p-8">

      <h1 className="text-3xl font-bold mb-6">
        📊 Email Category Intelligence
      </h1>

      {/* Filter Buttons */}
      <div className="flex gap-4 mb-8">
        {[1, 5, 10].map((d) => (
          <button
            key={d}
            onClick={() => setDays(d)}
            className={`px-4 py-2 rounded-lg ${
              days === d
                ? "bg-blue-500 text-white"
                : "bg-slate-700 text-slate-300"
            }`}
          >
            {d} Day{d > 1 ? "s" : ""}
          </button>
        ))}
      </div>

      {/* Pie Chart */}
      <CategoryChart categories={data.categories} />

    </div>
  )
}
