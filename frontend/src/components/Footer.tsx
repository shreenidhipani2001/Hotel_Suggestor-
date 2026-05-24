import styles from "./Footer.module.css";

const DATASET_URL =
  "https://huggingface.co/datasets/ManikaSaini/zomato-restaurant-recommendation";

export function Footer() {
  return (
    <footer className={styles.footer}>
      <div className={styles.inner}>
        <div className={styles.brand}>
          <span className={styles.logo}>SavorAI</span>
          <p className={styles.copy}>
            © {new Date().getFullYear()} SavorAI Concierge. All rights reserved.
          </p>
          <p className={styles.disclaimer}>
            Data from{" "}
            <a href={DATASET_URL} target="_blank" rel="noreferrer">
              Hugging Face Zomato dataset
            </a>
            . Not live Zomato data. AI via Groq.
          </p>
        </div>
        <nav className={styles.links} aria-label="Footer">
          <a href="#discover">Privacy Policy</a>
          <a href="#discover">Terms of Service</a>
          <a href="#discover">Contact Support</a>
          <a href="#discover">About AI</a>
        </nav>
      </div>
    </footer>
  );
}
