import { Flag } from "@/lib/types";

const FLAG_LABELS: Record<string, string> = {
  price_outlier: "Price outlier",
  duplicate: "Duplicate charge",
  unbundling: "Possible unbundling",
  upcoding: "Possible upcoding",
  quantity_mismatch: "Quantity mismatch",
  phantom_charge: "Phantom charge",
};

const CONFIDENCE_STYLES: Record<string, string> = {
  high: "bg-red-100 text-red-800 border-red-300",
  medium: "bg-amber-100 text-amber-800 border-amber-300",
  low: "bg-gray-100 text-gray-700 border-gray-300",
};

export default function FlagBadge({ flag }: { flag: Flag }) {
  return (
    <span
      title={flag.reason}
      className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-xs font-medium mr-1 mb-1 ${CONFIDENCE_STYLES[flag.confidence]}`}
    >
      {FLAG_LABELS[flag.type] || flag.type}
    </span>
  );
}
