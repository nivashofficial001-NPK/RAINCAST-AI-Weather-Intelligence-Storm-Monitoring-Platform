export function formatIST(iso?: string | null, opts?: { timeOnly?: boolean; dateOnly?: boolean }): string {
  if (!iso) return "Unavailable";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  if (opts?.timeOnly) {
    return d.toLocaleTimeString("en-IN", {
      timeZone: "Asia/Kolkata",
      hour: "2-digit",
      minute: "2-digit",
      hour12: true,
    });
  }
  if (opts?.dateOnly) {
    return d.toLocaleDateString("en-IN", {
      timeZone: "Asia/Kolkata",
      day: "2-digit",
      month: "short",
    });
  }
  return (
    d.toLocaleString("en-IN", {
      timeZone: "Asia/Kolkata",
      day: "2-digit",
      month: "short",
      hour: "2-digit",
      minute: "2-digit",
      hour12: true,
    }) + " IST"
  );
}

export function formatValue(val: number | string | null | undefined, digits = 1): string {
  if (val === null || val === undefined || val === "") return "Unavailable";
  if (typeof val === "number") {
    return Number.isFinite(val) ? val.toFixed(digits) : "Unavailable";
  }
  return val;
}

export function formatDurationSeconds(sec?: number | null): string {
  if (!sec || !Number.isFinite(sec)) return "Unavailable";
  const h = Math.floor(sec / 3600);
  const m = Math.round((sec % 3600) / 60);
  return `${h}h ${m}m`;
}

export function uvCategory(uv?: number | null): { label: string; color: string; advice: string } {
  if (uv === null || uv === undefined) {
    return { label: "Unavailable", color: "text-slate-400", advice: "UV data not provided by source." };
  }
  if (uv < 3) return { label: "Low (0–2)", color: "text-emerald-400", advice: "Minimal risk for most people." };
  if (uv < 6) return { label: "Moderate (3–5)", color: "text-yellow-400", advice: "Seek shade near midday; sunglasses recommended." };
  if (uv < 8) return { label: "High (6–7)", color: "text-orange-400", advice: "Reduce midday sun exposure; protective clothing." };
  if (uv < 11) return { label: "Very High (8–10)", color: "text-rose-400", advice: "Extra protection essential; avoid peak sun." };
  return { label: "Extreme (11+)", color: "text-purple-400", advice: "Avoid direct sun exposure between 10 AM and 4 PM." };
}

export function downloadCSV(filename: string, rows: Record<string, unknown>[]) {
  if (!rows.length) return;
  const headers = Object.keys(rows[0]);
  const csv = [
    headers.join(","),
    ...rows.map((r) =>
      headers
        .map((h) => {
          const val = r[h] ?? "";
          const escaped = String(val).replace(/"/g, '""');
          return `"${escaped}"`;
        })
        .join(",")
    ),
  ].join("\n");
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.setAttribute("download", filename);
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}
