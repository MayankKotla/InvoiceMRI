import { AnalyzedLineItem } from "@/lib/types";
import FlagBadge from "./FlagBadge";

function expectedRangeText(item: AnalyzedLineItem): string {
  if (!item.expected_price_high) return "No reference available";
  return `$${item.expected_price_low.toFixed(0)}–$${item.expected_price_high.toFixed(0)}`;
}

export default function ResultsTable({ items }: { items: AnalyzedLineItem[] }) {
  return (
    <div className="overflow-x-auto rounded-xl border bg-white">
      <table className="min-w-full text-sm">
        <thead className="bg-gray-50 text-left text-xs uppercase text-gray-500">
          <tr>
            <th className="px-4 py-3">Description</th>
            <th className="px-4 py-3">Code</th>
            <th className="px-4 py-3">Qty</th>
            <th className="px-4 py-3">Billed</th>
            <th className="px-4 py-3">Expected range</th>
            <th className="px-4 py-3">Variance</th>
            <th className="px-4 py-3">Flags</th>
          </tr>
        </thead>
        <tbody>
          {items.map((item) => (
            <tr key={item.id} className="border-t align-top">
              <td className="px-4 py-3 max-w-xs">
                <div className="font-medium text-gray-900">{item.description}</div>
                <div className="text-xs text-gray-500 mt-0.5">{item.plain_english_explanation}</div>
              </td>
              <td className="px-4 py-3 text-gray-600">{item.billing_code || "—"}</td>
              <td className="px-4 py-3">{item.quantity}</td>
              <td className="px-4 py-3 font-medium">${item.total_price.toFixed(2)}</td>
              <td className="px-4 py-3 text-gray-700">{expectedRangeText(item)}</td>
              <td className="px-4 py-3">
                {item.expected_price_high ? (
                  <span className={item.variance_pct > 0 ? "text-red-700" : "text-emerald-700"}>
                    {item.variance_pct > 0 ? "+" : ""}
                    {item.variance_pct.toFixed(0)}%
                  </span>
                ) : (
                  "—"
                )}
              </td>
              <td className="px-4 py-3">
                {item.flags.length === 0 ? (
                  <span className="text-gray-400 text-xs">None</span>
                ) : (
                  item.flags.map((flag, idx) => <FlagBadge key={idx} flag={flag} />)
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
