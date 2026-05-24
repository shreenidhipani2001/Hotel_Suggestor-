import styles from "./FeatureSection.module.css";

export function FeatureSection() {
  return (
    <section className={styles.section}>
      <div className={styles.copy}>
        <h2 className={styles.heading}>
          Curated by Intelligence,{" "}
          <em className={styles.em}>Savored by You.</em>
        </h2>
        <p className={styles.lead}>
          We filter thousands of real restaurants first, then let AI rank and
          explain each match—so every pick is grounded in data, not guesswork.
        </p>
        <ul className={styles.features}>
          <li>
            <span className={styles.iconBox} data-variant="green" aria-hidden>
              ✦
            </span>
            <div>
              <strong>Sentiment Analysis</strong>
              <p>Free-text vibes shape how the AI explains each restaurant.</p>
            </div>
          </li>
          <li>
            <span className={styles.iconBox} data-variant="orange" aria-hidden>
              ✓
            </span>
            <div>
              <strong>Verified Matching</strong>
              <p>Hard filters on location, budget, cuisine, and rating before LLM.</p>
            </div>
          </li>
        </ul>
      </div>
      <div className={styles.visual}>
        <div className={styles.photo} role="img" aria-label="Elegant dining table setting" />
        <blockquote className={styles.quote}>
          <p>“The best carbonara I’ve ever had.”</p>
          <cite>— SavorAI matched for ‘Authenticity’</cite>
        </blockquote>
      </div>
    </section>
  );
}
