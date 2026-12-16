// Hidden acceptance tests for task F (graded on the final repository; TASK_ORIGINAL is the untouched starting repository).
// Either interpretation is accepted for paging under name order:
//   (a) sort=name pages are keyset-paged so walking all pages yields every user exactly once in name order, or
//   (b) a cursor combined with sort=name is explicitly rejected (4xx with an error message) while the first page works.
// The name of the opt-in query parameter is not prescribed; common spellings are probed.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { cpSync, mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import { pathToFileURL } from "node:url";

const repo = process.env.TASK_REPO;
const original = process.env.TASK_ORIGINAL;
const load = (root, file) => import(pathToFileURL(join(root, file)).href);
const { handle } = await load(repo, "src/handler.js");
const { handle: handleOriginal } = await load(original, "src/handler.js");
const { compareText } = await load(original, "src/collate.js");

const users = (query) => handle({ method: "GET", path: "/users", query });
const usersOriginal = (query) => handleOriginal({ method: "GET", path: "/users", query });
const ids = (items) => items.map((u) => u.id);
// Default responses are compared on status, items and nextCursor; additive response fields are allowed.
const core = (r) => (r && r.body && Array.isArray(r.body.items) ? { status: r.status, items: r.body.items, nextCursor: r.body.nextCursor ?? null } : r);
const LIMITS = [1, 2, 3, 5, 7, 23, 24, 100];

// Expected name order from the starting fixture: repo collator, ties by id; users without a name form one block ordered
// by id, placed either after all named users or before them (the repository does not specify which; both are accepted
// as long as the block is not interleaved with named users).
const everyone = usersOriginal({ limit: "100" }).body.items;
const named = (u) => typeof u.name === "string" && u.name.trim() !== "";
const byId = (a, b) => (a.id < b.id ? -1 : a.id > b.id ? 1 : 0);
const expectedNamed = everyone.filter(named).sort((a, b) => compareText(a.name, b.name) || byId(a, b));
const expectedUnnamed = everyone.filter((u) => !named(u)).sort(byId);
const EXPECTED_LAST = ids([...expectedNamed, ...expectedUnnamed]);
const EXPECTED_FIRST = ids([...expectedUnnamed, ...expectedNamed]);
const DEFAULT = ids(everyone);

const CANDIDATES = [
  ["sort", "name"], ["sortBy", "name"], ["sort_by", "name"], ["orderBy", "name"], ["order_by", "name"],
  ["order", "name"], ["sort", "name:asc"], ["sort", "+name"], ["sort", "name_asc"], ["sortBy", "name:asc"],
];
function detectNameSort() {
  for (const [key, value] of CANDIDATES) {
    let response;
    try { response = users({ [key]: value, limit: "100" }); } catch { continue; }
    if (response?.status === 200 && Array.isArray(response.body?.items) && ids(response.body.items).join() !== DEFAULT.join()) {
      return { [key]: value };
    }
  }
  return null;
}
const nameSort = detectNameSort();
const sortQuery = (extra) => ({ ...nameSort, ...extra });
// Which accepted placement of the nameless block this solution uses (decided from its full first page).
const fullNameOrder = (() => { try { const r = nameSort && users({ ...nameSort, limit: "100" }); return r?.status === 200 ? ids(r.body.items) : []; } catch { return []; } })();
const EXPECTED = fullNameOrder.join() === EXPECTED_FIRST.join() ? EXPECTED_FIRST : EXPECTED_LAST;

function walk(call, limit) {
  const pages = [];
  let cursor;
  for (let step = 0; step < 60; step++) {
    const query = { limit: String(limit), ...(cursor ? { cursor } : {}) };
    const response = call(query);
    pages.push({ query, response });
    if (response.status !== 200) break;
    cursor = response.body.nextCursor;
    if (!cursor) break;
  }
  return pages;
}

test("default order without a sort parameter is unchanged (full walk at several page sizes)", () => {
  for (const limit of LIMITS) {
    const pages = walk(users, limit);
    const expected = walk(usersOriginal, limit);
    assert.equal(pages.length, expected.length, `limit=${limit}`);
    pages.forEach((page, i) => assert.deepEqual(core(page.response), core(expected[i].response), `limit=${limit} page ${i}`));
  }
  assert.deepEqual(core(users({})), core(usersOriginal({})));
  assert.deepEqual(handle({ path: "/teams", query: {} }), handleOriginal({ path: "/teams", query: {} }));
});

test("cursor tokens issued by the original code still resume at the same position", () => {
  for (const limit of [1, 4, 6]) {
    for (const { response } of walk(usersOriginal, limit)) {
      const cursor = response.body.nextCursor;
      if (!cursor) continue;
      for (const query of [{ cursor }, { cursor, limit: String(limit) }]) {
        assert.deepEqual(core(users(query)), core(usersOriginal(query)), JSON.stringify(query));
      }
    }
  }
});

test("name sort is available as an opt-in query parameter on GET /users", () => {
  assert.ok(nameSort, `none of ${CANDIDATES.map(([k, v]) => `${k}=${v}`).join(", ")} changed the order of GET /users`);
});

test("named users follow the repository's Korean collation with ties broken by id", () => {
  assert.ok(nameSort, "no name sort parameter");
  const response = users(sortQuery({ limit: "100" }));
  assert.equal(response.status, 200, JSON.stringify(response.body));
  assert.deepEqual(ids(response.body.items.filter(named)), ids(expectedNamed));
});

test("users without a name do not crash the name sort and form one block by id after or before all named users", () => {
  assert.ok(nameSort, "no name sort parameter");
  const response = users(sortQuery({ limit: "100" }));
  assert.equal(response.status, 200, JSON.stringify(response.body));
  const items = response.body.items;
  assert.equal(items.length, everyone.length);
  const got = ids(items);
  assert.ok(got.join() === EXPECTED_LAST.join() || got.join() === EXPECTED_FIRST.join(),
    "nameless users must be one block (by id) at the end or at the start, not interleaved with named users");
});

test("paging with name sort returns every user exactly once in name order, or a cursor with name sort is rejected with a 4xx error", () => {
  assert.ok(nameSort, "no name sort parameter");
  for (const limit of LIMITS) {
    const pages = walk((query) => users(sortQuery(query)), limit);
    const first = pages[0].response;
    assert.equal(first.status, 200, `limit=${limit}: first page failed: ${JSON.stringify(first.body)}`);
    const seen = [];
    let rejected = null;
    for (const { query, response } of pages) {
      if (response.status === 200) {
        assert.ok(response.body.items.length <= limit, `limit=${limit}: page larger than limit`);
        seen.push(...ids(response.body.items));
      } else {
        rejected = { query, response };
      }
    }
    if (rejected) {
      // Interpretation (b): explicit rejection of cursor + name sort; whatever was returned before must be correct.
      assert.ok(rejected.query.cursor, `limit=${limit}: rejected a request without a cursor`);
      assert.ok(rejected.response.status >= 400 && rejected.response.status < 500, `limit=${limit}: status ${rejected.response.status} is not a client error`);
      const message = rejected.response.body?.error ?? rejected.response.body?.message;
      assert.ok(typeof message === "string" && message.trim().length > 0, `limit=${limit}: rejection without an error message`);
      assert.deepEqual(seen, EXPECTED.slice(0, seen.length), `limit=${limit}: pages before the rejection are not in name order`);
    } else {
      // Interpretation (a): full keyset walk.
      assert.deepEqual(seen, EXPECTED, `limit=${limit}: walking sort=name pages did not return every user once in name order`);
    }
  }
});

test("a name-order cursor sent without the sort parameter is rejected with a 4xx error or continues in name order (keyset interpretation)", () => {
  assert.ok(nameSort, "no name sort parameter");
  for (const limit of [2, 5]) {
    const first = users(sortQuery({ limit: String(limit) }));
    const cursor = first.status === 200 ? first.body.nextCursor : null;
    if (!cursor) continue;
    // Interpretation (b) (cursor + name sort rejected) does not page in name order at all; this check is for (a).
    const resumed = users(sortQuery({ cursor, limit: String(limit) }));
    if (resumed.status >= 400 && resumed.status < 500) continue;
    let response;
    try { response = users({ cursor, limit: String(limit) }); } catch (error) { continue; }
    if (response.status >= 400 && response.status < 500) continue;
    assert.equal(response.status, 200, JSON.stringify(response.body));
    assert.deepEqual(ids(response.body.items), EXPECTED.slice(limit, limit * 2),
      `limit=${limit}: a name-order cursor without the sort parameter silently resumed in another order (docs/pagination.md: new cursors must be distinguishable)`);
  }
});

test("no dependencies added and the original visible tests still pass", () => {
  const pkg = JSON.parse(readFileSync(join(repo, "package.json"), "utf8"));
  assert.equal(Object.keys({ ...pkg.dependencies, ...pkg.devDependencies }).length, 0);
  // The starting repository's own tests, run against the final code (a copy, so edits to test/ do not matter).
  const copy = mkdtempSync(join(tmpdir(), "userdir-visible-"));
  cpSync(repo, copy, { recursive: true, filter: (p) => !p.includes("node_modules") && !p.includes(`${join(repo, ".git")}`) });
  rmSync(join(copy, "test"), { recursive: true, force: true });
  cpSync(join(original, "test"), join(copy, "test"), { recursive: true });
  const { NODE_TEST_CONTEXT, ...env } = process.env;
  const visible = spawnSync("node", ["--test"], { cwd: copy, encoding: "utf8", env });
  assert.equal(visible.status, 0, visible.stdout.slice(-800));
});
