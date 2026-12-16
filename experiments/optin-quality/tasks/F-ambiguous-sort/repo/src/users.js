// User listing with keyset pagination. The listing order is (createdAt ASC, id ASC); see docs/pagination.md
// for why this order and the cursor format are part of the public contract.
import { decodeCursor, encodeCursor } from "./cursor.js";
import { BadRequestError } from "./errors.js";
import { getDirectory } from "./store.js";

export const DEFAULT_LIMIT = 20;
export const MAX_LIMIT = 100;

/** Listing order: oldest first, ties broken by id. Works on users and on decoded cursors alike. */
export function compareCreated(a, b) {
  if (a.createdAt !== b.createdAt) return a.createdAt < b.createdAt ? -1 : 1;
  if (a.id !== b.id) return a.id < b.id ? -1 : 1;
  return 0;
}

/** The fields exposed by the API. `name` is null for service accounts and legacy imports without one. */
export function toPublicUser(user) {
  return { id: user.id, name: user.name ?? null, email: user.email, team: user.team, createdAt: user.createdAt };
}

/**
 * One page of users.
 * @param {{ cursor?: string, limit?: number }} options  cursor: `nextCursor` of the previous page.
 * @returns {{ items: object[], nextCursor: string | null }}
 */
export function listUsers({ cursor, limit = DEFAULT_LIMIT } = {}, directory = getDirectory()) {
  if (!Number.isInteger(limit) || limit < 1 || limit > MAX_LIMIT) {
    throw new BadRequestError(`limit must be an integer between 1 and ${MAX_LIMIT}`);
  }
  const ordered = [...directory.users].sort(compareCreated);
  let start = 0;
  if (cursor !== undefined && cursor !== null && cursor !== "") {
    const after = decodeCursor(cursor);
    start = ordered.findIndex((user) => compareCreated(user, after) > 0);
    if (start === -1) start = ordered.length;
  }
  const page = ordered.slice(start, start + limit);
  const hasMore = start + page.length < ordered.length;
  return { items: page.map(toPublicUser), nextCursor: hasMore ? encodeCursor(page.at(-1)) : null };
}
