import { useEffect, useState, type FormEvent } from "react";
import type { UserBudget, UserPreferences } from "../types/api";
import { IconArrowRight, IconMapPin, IconSpinner, IconStar, IconUtensils } from "./icons";
import { Combobox } from "./Combobox";
import styles from "./PreferenceForm.module.css";

const BUDGET_OPTIONS: { value: UserBudget; label: string }[] = [
  { value: "low", label: "Low" },
  { value: "medium", label: "Medium" },
  { value: "high", label: "High" },
];

const TOP_K_OPTIONS = [3, 5, 8, 10, 15, 20];
const MAX_ADDITIONAL_CHARS = 500;

export interface PreferenceFormValues {
  location: string;
  budget: UserBudget;
  cuisine: string;
  min_rating: number;
  additional_preferences: string;
  top_k: number;
}

interface PreferenceFormProps {
  locations: string[];
  cuisines: string[];
  initialValues?: Partial<PreferenceFormValues>;
  loading: boolean;
  onSubmit: (preferences: UserPreferences) => void;
  vibeText?: string;
}

const DEFAULT_VALUES: PreferenceFormValues = {
  location: "Bangalore",
  budget: "medium",
  cuisine: "Italian",
  min_rating: 4.0,
  additional_preferences: "",
  top_k: 5,
};

export function PreferenceForm({
  locations,
  cuisines,
  initialValues,
  loading,
  onSubmit,
  vibeText,
}: PreferenceFormProps) {
  const [location, setLocation] = useState(
    () => initialValues?.location ?? DEFAULT_VALUES.location,
  );
  const [cuisine, setCuisine] = useState(
    () => initialValues?.cuisine ?? DEFAULT_VALUES.cuisine,
  );
  const [budget, setBudget] = useState<UserBudget>(
    () => initialValues?.budget ?? DEFAULT_VALUES.budget,
  );
  const [minRating, setMinRating] = useState(
    () => initialValues?.min_rating ?? DEFAULT_VALUES.min_rating,
  );
  const [topK, setTopK] = useState(
    () => initialValues?.top_k ?? DEFAULT_VALUES.top_k,
  );
  const [additional, setAdditional] = useState(
    () =>
      initialValues?.additional_preferences ??
      DEFAULT_VALUES.additional_preferences,
  );
  const [locationError, setLocationError] = useState<string | null>(null);

  useEffect(() => {
    if (vibeText !== undefined) {
      setAdditional(vibeText);
    }
  }, [vibeText]);

  const validateLocation = (value: string) => {
    const trimmed = value.trim();
    if (!trimmed) {
      setLocationError("Please select a valid location.");
      return false;
    }
    if (locations.length > 0) {
      const match = locations.some(
        (loc) => loc.toLowerCase() === trimmed.toLowerCase(),
      );
      if (!match) {
        setLocationError("Please select a valid location from the list.");
        return false;
      }
    }
    setLocationError(null);
    return true;
  };

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (!validateLocation(location)) return;

    const payload: UserPreferences = {
      location: location.trim(),
      budget,
      cuisine: cuisine.trim(),
      min_rating: minRating,
      top_k: topK,
    };

    const extras = additional.trim();
    if (extras) {
      payload.additional_preferences = extras.slice(0, MAX_ADDITIONAL_CHARS);
    }

    onSubmit(payload);
  };

  const adjustRating = (delta: number) => {
    setMinRating((r) => Math.min(5, Math.max(0, Math.round((r + delta) * 10) / 10)));
  };

  return (
    <form
      className={styles.card}
      onSubmit={handleSubmit}
      aria-busy={loading}
      id="discover"
    >
      <div className={styles.row2}>
        <Combobox
          id="location"
          label="Location"
          value={location}
          options={locations}
          onChange={(v) => {
            setLocation(v);
            if (locationError) validateLocation(v);
          }}
          placeholder="Bangalore"
          disabled={loading}
          required
          icon={<IconMapPin />}
          error={locationError}
        />
        <Combobox
          id="cuisine"
          label="Cuisine"
          value={cuisine}
          options={cuisines}
          onChange={setCuisine}
          placeholder="Italian"
          disabled={loading}
          required
          icon={<IconUtensils />}
        />
      </div>

      <div className={styles.row3}>
        <div className={styles.field}>
          <span className={styles.label}>Budget</span>
          <div className={styles.segmented} role="group" aria-label="Budget">
            {BUDGET_OPTIONS.map((opt) => (
              <button
                key={opt.value}
                type="button"
                className={
                  budget === opt.value ? styles.segmentActive : styles.segment
                }
                onClick={() => setBudget(opt.value)}
                disabled={loading}
                aria-pressed={budget === opt.value}
              >
                {opt.label}
              </button>
            ))}
          </div>
        </div>

        <div className={styles.field}>
          <span className={styles.label}>Min rating</span>
          <div className={styles.stepper}>
            <button
              type="button"
              className={styles.stepBtn}
              onClick={() => adjustRating(-0.1)}
              disabled={loading || minRating <= 0}
              aria-label="Decrease rating"
            >
              −
            </button>
            <span className={styles.stepValue}>
              <IconStar className={styles.starIcon} />
              {minRating.toFixed(1)}
            </span>
            <button
              type="button"
              className={styles.stepBtn}
              onClick={() => adjustRating(0.1)}
              disabled={loading || minRating >= 5}
              aria-label="Increase rating"
            >
              +
            </button>
          </div>
        </div>

        <div className={styles.field}>
          <label htmlFor="top_k" className={styles.label}>
            # Results
          </label>
          <select
            id="top_k"
            className={styles.select}
            value={topK}
            onChange={(e) => setTopK(Number(e.target.value))}
            disabled={loading}
          >
            {TOP_K_OPTIONS.map((n) => (
              <option key={n} value={n}>
                {n} Picks
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className={styles.field}>
        <label htmlFor="additional_preferences" className={styles.label}>
          Vibe &amp; features
        </label>
        <textarea
          id="additional_preferences"
          className={styles.textarea}
          rows={2}
          maxLength={MAX_ADDITIONAL_CHARS}
          value={additional}
          onChange={(e) => setAdditional(e.target.value)}
          placeholder="family-friendly, outdoor seating"
          disabled={loading}
        />
      </div>

      <button type="submit" className={styles.submit} disabled={loading}>
        {loading ? (
          <>
            <IconSpinner className={styles.spin} />
            Finding recommendations…
          </>
        ) : (
          <>
            Get recommendations
            <IconArrowRight />
          </>
        )}
      </button>
    </form>
  );
}
