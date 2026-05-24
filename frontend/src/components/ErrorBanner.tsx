import { IconAlert } from "./icons";
import styles from "./ErrorBanner.module.css";

interface ErrorBannerProps {
  title?: string;
  message: string;
  variant?: "error" | "warning";
  onDismiss?: () => void;
}

export function ErrorBanner({
  title,
  message,
  variant = "error",
  onDismiss,
}: ErrorBannerProps) {
  return (
    <div
      className={variant === "warning" ? styles.bannerWarning : styles.banner}
      role="alert"
    >
      <IconAlert className={styles.icon} />
      <div className={styles.content}>
        {title && <strong className={styles.title}>{title}</strong>}
        <p className={styles.message}>{message}</p>
      </div>
      {onDismiss && (
        <button
          type="button"
          className={styles.dismiss}
          onClick={onDismiss}
          aria-label="Dismiss"
        >
          ×
        </button>
      )}
    </div>
  );
}
