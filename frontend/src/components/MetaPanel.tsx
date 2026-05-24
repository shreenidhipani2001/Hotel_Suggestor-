import { useState } from "react";
import { IconChevronDown, IconSparkles } from "./icons";
import styles from "./MetaPanel.module.css";

interface MetaPanelProps {
  meta: Record<string, unknown>;
}

export function MetaPanel({ meta }: MetaPanelProps) {
  const [open, setOpen] = useState(false);

  if (!meta || Object.keys(meta).length === 0) {
    return null;
  }

  const totalBeforeCap = meta.total_matches_before_cap ?? meta.total_before_cap;
  const candidates = meta.candidates_considered ?? meta.candidates_sent_to_llm;
  const filters = meta.filters_applied ?? meta.applied_filters;

  return (
    <div className={styles.wrap}>
      <button
        type="button"
        className={styles.toggle}
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
      >
        <IconSparkles size={16} />
        How this search worked
        <IconChevronDown className={open ? styles.chevronOpen : styles.chevron} />
      </button>
      {open && (
        <div className={styles.panel}>
          {totalBeforeCap != null && (
            <p>
              <strong>Matches before cap:</strong> {String(totalBeforeCap)}
            </p>
          )}
          {candidates != null && (
            <p>
              <strong>Candidates sent to AI:</strong> {String(candidates)}
            </p>
          )}
          {filters != null && (
            <p>
              <strong>Filters applied:</strong>{" "}
              {Array.isArray(filters)
                ? filters.join(", ")
                : typeof filters === "object"
                  ? JSON.stringify(filters)
                  : String(filters)}
            </p>
          )}
          {meta.request_id != null && (
            <p className={styles.muted}>
              Request ID: <code>{String(meta.request_id)}</code>
            </p>
          )}
        </div>
      )}
    </div>
  );
}
