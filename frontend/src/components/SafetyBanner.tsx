import { ShieldAlert } from "lucide-react";

export function SafetyBanner() {
  return (
    <div
      role="note"
      aria-label="Medical safety disclaimer"
      className="border-b border-amber-200 bg-amber-50 px-4 py-2 text-xs text-amber-900"
    >
      <div className="mx-auto flex max-w-6xl items-center gap-2">
        <ShieldAlert className="h-4 w-4 shrink-0 text-amber-700" aria-hidden="true" />
        <span>
          <strong>Safety Notice:</strong> MediFind shows availability and AI risk predictions only—never
          medical advice, dosage guidance, or substitute recommendations. Please consult a doctor or
          pharmacist before using any alternative.
        </span>
      </div>
    </div>
  );
}
