import styles from "./Header.module.css";

type NavItem =
  | { id: string; label: string; active: true }
  | { id: string; label: string; disabled: true };

const NAV: NavItem[] = [
  { id: "discover", label: "Discover", active: true },
  { id: "saved", label: "Saved", disabled: true },
  { id: "journeys", label: "Journeys", disabled: true },
];

export function Header() {
  return (
    <header className={styles.header}>
      <div className={styles.inner}>
        <a href="/" className={styles.logo}>
          SavorAI
        </a>

        <nav className={styles.nav} aria-label="Main">
          {NAV.map((item) =>
            "disabled" in item ? (
              <span
                key={item.id}
                className={styles.navLinkDisabled}
                title="Coming soon"
              >
                {item.label}
              </span>
            ) : (
              <a
                key={item.id}
                href="#discover"
                className={
                  "active" in item ? styles.navLinkActive : styles.navLink
                }
                aria-current={"active" in item ? "page" : undefined}
              >
                {item.label}
              </a>
            ),
          )}
        </nav>

        <div className={styles.actions}>
          <button type="button" className={styles.iconBtn} aria-label="Notifications">
            <span className={styles.iconWrap} aria-hidden>
              🔔
            </span>
          </button>
          <button type="button" className={styles.avatar} aria-label="Profile">
            <span aria-hidden>👤</span>
          </button>
        </div>
      </div>
    </header>
  );
}
