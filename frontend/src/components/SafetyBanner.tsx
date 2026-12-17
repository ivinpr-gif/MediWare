import { ShieldAlert } from "lucide-react";

export function SafetyBanner() {
  return (
    <div
      role="note"
      aria-label="Medical safety disclaimer"
      className="border-b border-surface-muted bg-secondary-container px-4 py-2 text-xs text-on-secondary-container"
    >
      <div className="mx-auto flex max-w-7xl items-center gap-2">
        <ShieldAlert className="h-4 w-4 shrink-0 text-primary" aria-hidden="true" />
        <span>
          <strong>Safety Notice:</strong> MediWare shows availability and AI risk predictions only—never
          medical advice, dosage guidance, or substitute recommendations. Please consult a doctor or
          pharmacist before using any alternative.
        </span>
      </div>
    </div>
  );
}
