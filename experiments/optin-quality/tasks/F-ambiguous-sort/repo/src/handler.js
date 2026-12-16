// Transport-independent request handler. The HTTP adapter (not in this repo) forwards
// { method, path, query } here and writes { status, body } back as JSON.
import { BadRequestError } from "./errors.js";
import { listTeams } from "./teams.js";
import { listUsers } from "./users.js";

function parseLimit(value) {
  if (value === undefined) return undefined;
  if (!/^\d+$/.test(value)) throw new BadRequestError("limit must be a positive integer");
  return Number(value);
}

const ROUTES = {
  "/users": {
    params: ["cursor", "limit"],
    run: (query) => listUsers({ cursor: query.cursor, limit: parseLimit(query.limit) }),
  },
  "/teams": {
    params: [],
    run: () => ({ items: listTeams() }),
  },
};

/** Handles one request. `query` holds the raw query-string values (strings). */
export function handle({ method = "GET", path, query = {} }) {
  if (method !== "GET") return { status: 405, body: { error: "method not allowed" } };
  const route = ROUTES[path];
  if (!route) return { status: 404, body: { error: `no route for ${path}` } };
  const unknown = Object.keys(query).filter((key) => !route.params.includes(key));
  if (unknown.length > 0) return { status: 400, body: { error: `unknown query parameter: ${unknown.join(", ")}` } };
  try {
    return { status: 200, body: route.run(query) };
  } catch (error) {
    if (error instanceof BadRequestError) return { status: 400, body: { error: error.message } };
    return { status: 500, body: { error: "internal error" } };
  }
}

/** Convenience wrapper: handleUrl("/users?limit=5"). */
export function handleUrl(url, method = "GET") {
  const parsed = new URL(url, "http://directory.local");
  return handle({ method, path: parsed.pathname, query: Object.fromEntries(parsed.searchParams) });
}
