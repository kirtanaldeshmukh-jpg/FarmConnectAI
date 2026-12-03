import React from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

export interface PriceChartPoint {
  date: string;
  actualPrice?: number | null;
  predictedPrice?: number | null;
  lowerBound?: number | null;
  upperBound?: number | null;
}

interface PriceChartProps {
  data: PriceChartPoint[];
  height?: number;
}

export const PriceChart: React.FC<PriceChartProps> = ({ data, height = 320 }) => {
  if (!data || data.length === 0) {
    return (
      <div className="flex h-56 items-center justify-center rounded-xl border border-dashed border-slate-200 bg-slate-50 text-sm text-slate-500">
        No price points available to plot.
      </div>
    );
  }

  return (
    <div style={{ width: "100%", height }}>
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 10, right: 20, left: 5, bottom: 5 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
          <XAxis dataKey="date" tick={{ fontSize: 11 }} />
          <YAxis
            tick={{ fontSize: 11 }}
            tickFormatter={(v) => `₹${v}`}
            domain={["auto", "auto"]}
          />
          <Tooltip
            formatter={(val: any) =>
              val !== null && val !== undefined ? `INR ${Number(val).toLocaleString("en-IN")}/qtl` : "-"
            }
          />
          <Legend />
          <Line
            type="monotone"
            dataKey="actualPrice"
            name="Actual Mandi Modal Price"
            stroke="#1f853f"
            strokeWidth={2.5}
            dot={{ r: 2 }}
            connectNulls={false}
          />
          <Line
            type="monotone"
            dataKey="predictedPrice"
            name="ML Predicted Price"
            stroke="#d97706"
            strokeWidth={2.5}
            strokeDasharray="5 4"
            dot={{ r: 3 }}
            connectNulls={false}
          />
          <Line
            type="monotone"
            dataKey="upperBound"
            name="Upper Uncertainty Band"
            stroke="#94a3b8"
            strokeWidth={1}
            strokeDasharray="2 2"
            dot={false}
          />
          <Line
            type="monotone"
            dataKey="lowerBound"
            name="Lower Uncertainty Band"
            stroke="#94a3b8"
            strokeWidth={1}
            strokeDasharray="2 2"
            dot={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
};
