import assert from "node:assert/strict";
import test from "node:test";
import { decodeCursor, encodeCursor } from "../src/cursor.js";
import { BadRequestError } from "../src/errors.js";
import { listUsers } from "../src/users.js";

test("first page is the oldest users, with a cursor", () => {
  const page = listUsers({ limit: 3 });
  assert.deepEqual(page.items.map((u) => u.id), ["u001", "u002", "u003"]);
  assert.equal(typeof page.nextCursor, "string");
});

test("walking all pages returns every user once, oldest first", () => {
  const seen = [];
  let cursor;
  do {
    const page = listUsers({ cursor, limit: 5 });
    seen.push(...page.items);
    cursor = page.nextCursor;
  } while (cursor);
  assert.equal(seen.length, 24);
  assert.equal(new Set(seen.map((u) => u.id)).size, 24);
  const keys = seen.map((u) => `${u.createdAt}|${u.id}`);
  assert.deepEqual(keys, [...keys].sort());
});

test("users without a name are listed with name null", () => {
  const { items } = listUsers({ limit: 100 });
  assert.deepEqual(items.filter((u) => u.name === null).map((u) => u.id), ["u004", "u010", "u019"]);
});

test("cursor tokens round-trip and garbage is rejected", () => {
  assert.deepEqual(decodeCursor(encodeCursor({ createdAt: "2024-01-15T09:30:00.000Z", id: "u018" })), {
    createdAt: "2024-01-15T09:30:00.000Z",
    id: "u018",
  });
  assert.throws(() => decodeCursor("not-a-cursor"), BadRequestError);
  assert.throws(() => listUsers({ limit: 0 }), BadRequestError);
});
