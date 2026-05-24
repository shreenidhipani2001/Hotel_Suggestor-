/** P6.5 — Structured console logging for frontend errors. */

const PREFIX = "[restaurant-reco]";

export function logError(context: string, error: unknown): void {
  if (error instanceof Error) {
    console.error(`${PREFIX} ${context}`, error.message, error);
  } else {
    console.error(`${PREFIX} ${context}`, error);
  }
}

export function logInfo(context: string, detail?: unknown): void {
  if (detail !== undefined) {
    console.info(`${PREFIX} ${context}`, detail);
  } else {
    console.info(`${PREFIX} ${context}`);
  }
}
