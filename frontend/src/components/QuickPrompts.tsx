import styles from "./QuickPrompts.module.css";

const PROMPTS = [
  "Romantic date night",
  "Best pasta for kids",
  "Late night cocktails",
] as const;

interface QuickPromptsProps {
  onSelect: (text: string) => void;
  disabled?: boolean;
}

export function QuickPrompts({ onSelect, disabled }: QuickPromptsProps) {
  return (
    <div className={styles.wrap}>
      <span className={styles.label}>Quick prompts:</span>
      <div className={styles.pills}>
        {PROMPTS.map((text) => (
          <button
            key={text}
            type="button"
            className={styles.pill}
            onClick={() => onSelect(text)}
            disabled={disabled}
          >
            {text}
          </button>
        ))}
      </div>
    </div>
  );
}
