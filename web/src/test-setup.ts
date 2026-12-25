import "@testing-library/jest-dom/vitest";

// Newer Node ships a global `localStorage` stub without methods unless it is given a
// file; it shadows jsdom's. Install an in-memory Storage so components can persist.
if (typeof globalThis.localStorage?.getItem !== "function") {
  const data = new Map<string, string>();
  const memory: Storage = {
    get length() {
      return data.size;
    },
    clear: () => data.clear(),
    getItem: (key) => data.get(key) ?? null,
    key: (index) => [...data.keys()][index] ?? null,
    removeItem: (key) => void data.delete(key),
    setItem: (key, value) => void data.set(key, String(value)),
  };
  Object.defineProperty(globalThis, "localStorage", {
    value: memory,
    configurable: true,
  });
}
