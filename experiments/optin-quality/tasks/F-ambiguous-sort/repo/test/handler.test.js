import assert from "node:assert/strict";
import test from "node:test";
import { handle, handleUrl } from "../src/handler.js";

test("GET /users returns a page", () => {
  const { status, body } = handleUrl("/users?limit=2");
  assert.equal(status, 200);
  assert.equal(body.items.length, 2);
  const next = handle({ path: "/users", query: { limit: "2", cursor: body.nextCursor } });
  assert.deepEqual(next.body.items.map((u) => u.id), ["u003", "u004"]);
});

test("bad input is a 400, not a crash", () => {
  assert.equal(handleUrl("/users?limit=abc").status, 400);
  assert.equal(handleUrl("/users?cursor=%%%").status, 400);
  assert.equal(handleUrl("/users?page=2").status, 400);
});

test("GET /teams orders teams with the Korean collation", () => {
  const { status, body } = handleUrl("/teams");
  assert.equal(status, 200);
  assert.deepEqual(body.items.map((t) => t.name), ["운영팀", "플랫폼팀", "Data", "support", "Team 2", "Team 10"]);
  assert.equal(body.items.reduce((sum, t) => sum + t.members, 0), 24);
});

test("unknown routes and methods", () => {
  assert.equal(handleUrl("/groups").status, 404);
  assert.equal(handleUrl("/users", "POST").status, 405);
});
