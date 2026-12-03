import React from "react";
import { AlertTriangle, CheckCircle2, Clock } from "lucide-react";

interface Props {
  status?: string | null;
  label?: string | null;
  arrivalDate?: string | null;
  ageDays?: number | null;
}

export const FreshnessBadge: React.FC<Props> = ({ status, label, arrivalDate, ageDays }) => {
  let cls = "border-slate-200 bg-slate-100 text-slate-700";
  let Icon = AlertTriangle;
  let text = label || "No data available";

  if (status === "recent_report") {
    cls = "border-emerald-200 bg-emerald-50 text-emerald-800";
    Icon = CheckCircle2;
    text = label || "Recent report";
  } else if (status === "delayed_report") {
    cls = "border-amber-200 bg-amber-50 text-amber-800";
    Icon = Clock;
    text = label || "Delayed report";
  } else if (status === "old_report") {
    cls = "border-rose-200 bg-rose-50 text-rose-800";
    Icon = AlertTriangle;
    text = label || "Old report";
  } else if (!status && arrivalDate) {
    const diff = Math.max(
      0,
      Math.floor((Date.now() - new Date(arrivalDate).getTime()) / (1000 * 60 * 60 * 24))
    );
    if (diff <= 7) {
      cls = "border-emerald-200 bg-emerald-50 text-emerald-800";
      Icon = CheckCircle2;
      text = "Recent report";
    } else if (diff <= 30) {
      cls = "border-amber-200 bg-amber-50 text-amber-800";
      Icon = Clock;
      text = "Delayed report";
    } else {
      cls = "border-rose-200 bg-rose-50 text-rose-800";
      Icon = AlertTriangle;
      text = "Old report";
    }
  }

  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${cls}`}
      title={arrivalDate ? `Reported ${arrivalDate}${ageDays != null ? ` (${ageDays} days old)` : ""}` : text}
    >
      <Icon className="h-3 w-3 shrink-0" />
      <span>{text}</span>
    </span>
  );
};
