const STORAGE_KEY = "viewedPlayers";
const MAX_HISTORY = 20;

export function recordPlayerView(playerID: string): void {
  if (typeof window === "undefined") return;
  const current = getViewHistory();
  const next = [playerID, ...current.filter((id) => id !== playerID)].slice(0, MAX_HISTORY);
  window.localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
}

export function getViewHistory(): string[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    const parsed = raw ? JSON.parse(raw) : [];
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}
