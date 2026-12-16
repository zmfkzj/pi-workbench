// Shared locale-aware text ordering for everything shown to the operations team.
// Hangul sorts before Latin, case and accents do not affect the order ("alice" ~ "Alice", "Émile" ~ "Emile"),
// and digit runs compare numerically ("Team 2" < "Team 10"). Use this instead of `<` or a bare localeCompare().
const collator = new Intl.Collator("ko", { sensitivity: "base", numeric: true });

/** Compares two strings in the directory's display order (negative, zero or positive). */
export function compareText(a, b) {
  return collator.compare(a, b);
}

/** A sorted copy of `items`, ordered by the text returned from `key(item)`. */
export function sortByText(items, key) {
  return [...items].sort((x, y) => compareText(key(x), key(y)));
}
