import { AnalysisResult } from "@/lib/types";

export default function AIHelperPanel({ result }: { result: AnalysisResult }) {
  const flaggedCount = result.line_items.filter((i) => i.flags.length > 0).length;

  return (
    <div className="rounded-xl border bg-emerald-50 border-emerald-200 p-5">
      <div className="flex items-center gap-2 mb-2">
        <span className="inline-flex h-7 w-7 items-center justify-center rounded-full bg-emerald-600 text-white text-sm font-semibold">
          AI
        </span>
        <h2 className="font-semibold text-gray-900">Here's what I found on your bill</h2>
      </div>
      <p className="text-sm text-gray-800 leading-relaxed">{result.summary_narrative}</p>
      <div className="mt-3 flex gap-6 text-sm">
        <div>
          <div className="text-gray-500">Total billed</div>
          <div className="font-semibold">${result.total_billed.toFixed(2)}</div>
        </div>
        <div>
          <div className="text-gray-500">Expected (fair-price est.)</div>
          <div className="font-semibold">${result.total_expected.toFixed(2)}</div>
        </div>
        <div>
          <div className="text-gray-500">Possible overbilling</div>
          <div className="font-semibold text-red-700">
            ${result.estimated_overbilling.toFixed(2)}
          </div>
        </div>
        <div>
          <div className="text-gray-500">Items flagged</div>
          <div className="font-semibold">
            {flaggedCount} / {result.line_items.length}
          </div>
        </div>
      </div>
    </div>
  );
}
