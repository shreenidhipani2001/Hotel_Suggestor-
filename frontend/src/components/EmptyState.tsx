import styles from "./EmptyState.module.css";

interface EmptyStateProps {
  message?: string;
}

export function EmptyState({
  message = "No restaurants matched your filters.",
}: EmptyStateProps) {
  return (
    <div className={styles.wrap} role="status">
      <div className={styles.icon} aria-hidden>
        🍽️
      </div>
      <h3 className={styles.title}>No matches found</h3>
      <p className={styles.message}>{message}</p>
      <ul className={styles.tips}>
        <li>Try a broader location (city instead of area)</li>
        <li>Lower the minimum rating</li>
        <li>Change cuisine or budget band</li>
      </ul>
    </div>
  );
}
