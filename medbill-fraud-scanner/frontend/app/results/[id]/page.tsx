"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { getAnalysis, getReportUrl } from "@/lib/api";
import { AnalysisResult } from "@/lib/types";
import AIHelperPanel from "@/components/AIHelperPanel";
import ResultsTable from "@/components/ResultsTable";

export default function ResultsPage() {
  const params = useParams<{ id: string }>();
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!params?.id) return;
    getAnalysis(params.id)
      .then(setResult)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load results."));
  }, [params?.id]);

  if (error) {
    return (
      <div className="max-w-3xl mx-auto px-6 py-16 text-center">
        <p className="text-red-700">{error}</p>
        <a href="/" className="text-emerald-700 underline mt-4 inline-block">
          Upload a different bill
        </a>
      </div>
    );
  }

  if (!result) {
    return (
      <div className="max-w-3xl mx-auto px-6 py-16 text-center text-gray-500">
        Loading your results...
      </div>
    );
  }

  return (
    <div className="max-w-5xl mx-auto px-6 py-10 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Bill Analysis</h1>
          <p className="text-sm text-gray-500">
            {result.provider_name || "Provider not identified"}
            {result.date_of_service ? ` · ${result.date_of_service}` : ""}
          </p>
        </div>
        <a
          href={getReportUrl(result.document_id)}
          className="rounded-lg bg-emerald-700 text-white text-sm font-medium px-4 py-2 hover:bg-emerald-800"
        >
          Download detailed report (PDF)
        </a>
      </div>

      <AIHelperPanel result={result} />

      <ResultsTable items={result.line_items} />
    </div>
  );
}
