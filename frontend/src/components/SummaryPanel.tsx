import { IconQuote } from "./icons";
import styles from "./SummaryPanel.module.css";

interface SummaryPanelProps {
  summary: string;
}

export function SummaryPanel({ summary }: SummaryPanelProps) {
  return (
    <div className={styles.panel}>
      <IconQuote className={styles.quoteIcon} />
      <blockquote className={styles.text}>{summary}</blockquote>
      <p className={styles.attribution}>
        <span className={styles.line} aria-hidden />
        SavorAI Concierge Analysis
      </p>
    </div>
  );
}
