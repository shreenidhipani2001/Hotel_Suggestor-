import styles from "./SkeletonGrid.module.css";

export function SkeletonGrid() {
  return (
    <div className={styles.section}>
      <h2 className={styles.title}>Curating Your Experience</h2>
      <p className={styles.subtitle}>
        Usually takes 2–15 seconds while our AI ranks the best matches for you.
      </p>
      <div className={styles.gridOuter}>
        <div className={styles.grid}>
        {[1, 2, 3].map((i) => (
          <div key={i} className={styles.card}>
            <div className={styles.image} />
            <div className={styles.lines}>
              <div className={`${styles.line} ${styles.lineLong}`} />
              <div className={`${styles.line} ${styles.lineMed}`} />
              <div className={styles.tags}>
                <div className={styles.tag} />
                <div className={styles.tag} />
              </div>
              <div className={styles.insight}>
                <div className={styles.insightLine} />
              </div>
            </div>
          </div>
        ))}
        </div>
      </div>
    </div>
  );
}
