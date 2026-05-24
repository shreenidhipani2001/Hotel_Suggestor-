import styles from "./LoadingSpinner.module.css";

interface LoadingSpinnerProps {
  message?: string;
}

export function LoadingSpinner({
  message = "Ranking restaurants with AI…",
}: LoadingSpinnerProps) {
  return (
    <div className={styles.wrap} role="status" aria-live="polite">
      <div className={styles.spinner} aria-hidden="true" />
      <p className={styles.message}>{message}</p>
      <p className={styles.hint}>This usually takes 2–15 seconds.</p>
    </div>
  );
}
