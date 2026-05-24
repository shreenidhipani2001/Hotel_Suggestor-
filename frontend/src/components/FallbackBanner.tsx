import { IconInfo } from "./icons";
import styles from "./FallbackBanner.module.css";

export function FallbackBanner() {
  return (
    <div className={styles.banner} role="status">
      <IconInfo className={styles.icon} />
      <div>
        <strong>Showing rating-based picks while AI is unavailable.</strong>
        <p>Results are ordered by rating with template explanations.</p>
      </div>
    </div>
  );
}
