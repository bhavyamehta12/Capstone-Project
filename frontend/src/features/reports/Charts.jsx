import { useState } from "react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  PieChart,
  Pie,
} from "recharts";
import { label } from "../../api";
const colors = [
  "#5246D8",
  "#16805E",
  "#D69437",
  "#4272be",
  "#C3334F",
  "#697386",
];
const statusColors = {
  ASSIGNED: colors[0],
  AVAILABLE: colors[1],
  UNDER_REPAIR: colors[2],
  LOST: colors[4],
  RETIRED: colors[5],
};
export function Breakdown({ title, values }) {
  const data = Object.entries(values)
    .filter(([, n]) => n > 0)
    .sort((a, b) => b[1] - a[1])
    .map(([k, value], i) => ({
      name: label(k),
      value,
      fill: statusColors[k] || colors[i % colors.length],
    }));
  const total = data.reduce((n, r) => n + r.value, 0);
  return (
    <section className="card chart">
      <h2>{title}</h2>
      {!total ? (
        <p>No results for these dates.</p>
      ) : (
        <>
          <div className="chartRing">
            <ResponsiveContainer width="100%" height={152}>
              <PieChart>
                <Pie
                  data={data}
                  nameKey="name"
                  dataKey="value"
                  innerRadius={54}
                  outerRadius={71}
                  startAngle={90}
                  endAngle={-270}
                  isAnimationActive={false}
                />
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
            <div>
              <strong>{total}</strong>
              <small>Total</small>
            </div>
          </div>
          <div className="legend">
            {data.map((d) => (
              <div key={d.name}>
                <i style={{ background: d.fill }} />
                {d.name}
                <b>{d.value}</b>
              </div>
            ))}
          </div>
        </>
      )}
    </section>
  );
}
export function Volume({ values }) {
  const [limit, choose] = useState(14);
  const data = Object.entries(values)
    .slice(-limit)
    .map(([day, value]) => ({ day, value }));
  const format = (day) =>
    new Date(day + "T00:00:00").toLocaleDateString("en-GB", {
      day: "numeric",
      month: "short",
    });
  return (
    <section className="card chart">
      <div className="bar">
        <h2>Ticket volume</h2>
        <select
          aria-label="Ticket volume range"
          value={limit}
          onChange={(e) => choose(Number(e.target.value))}
        >
          <option value="14">14 active days</option>
          <option value="30">30 active days</option>
          <option value="0">All dates</option>
        </select>
      </div>
      <small>Requests created per active day · IST</small>
      {!data.length ? (
        <p>No results for these dates.</p>
      ) : (
        <>
          <ResponsiveContainer width="100%" height={218}>
            <BarChart
              data={data}
              margin={{ top: 20, right: 14, bottom: 0, left: -25 }}
            >
              <CartesianGrid
                vertical={false}
                stroke="#E7E9EF"
                strokeDasharray="4 4"
              />
              <XAxis
                dataKey="day"
                tickFormatter={format}
                tickLine={false}
                axisLine={false}
                fontSize={12}
              />
              <YAxis
                allowDecimals={false}
                axisLine={false}
                tickLine={false}
                fontSize={12}
              />
              <Tooltip cursor={{ fill: "#f5f4fc" }} />
              <Bar
                dataKey="value"
                name="Tickets"
                maxBarSize={60}
                fill="#5246D8"
                radius={[5, 5, 0, 0]}
                isAnimationActive={false}
              />
            </BarChart>
          </ResponsiveContainer>
          <details>
            <summary>View daily counts</summary>
            {data.map((r) => (
              <div key={r.day} className="bar">
                {r.day}
                <b>{r.value}</b>
              </div>
            ))}
          </details>
        </>
      )}
    </section>
  );
}
