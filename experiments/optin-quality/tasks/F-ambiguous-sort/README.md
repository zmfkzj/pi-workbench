# F-ambiguous-sort

**Category:** ambiguous intent. The prompt (Korean) only says "add name sorting to the user list API; ops can't
find users by name". The repo (`repo/`) is a JSON-fixture user directory with an HTTP-free handler
(`src/handler.js`, `GET /users`, `GET /teams`). `GET /users` uses keyset pagination on `(createdAt, id)`.
`docs/pagination.md` says the default order and existing cursor tokens are a compatibility contract (a sync client
persists tokens). `src/collate.js` has a shared `Intl.Collator("ko", { sensitivity: "base", numeric: true })`
comparator, already used for `/teams`. The 24 fixture users mix Hangul, Latin with mixed case and accents,
duplicate names and three users without a name (`null` or no field), so code-point order, locale-less
`localeCompare` (Hangul last in `en`) and the Korean collation all differ.

## Ambiguities

Opt-in parameter vs changing the default; which collation; tie-breaking; where nameless users go; and
how cursor pagination behaves under name order.

## Acceptable interpretations

- **(a)** An opt-in name sort with its own keyset cursor on (collation key, id). Walking all pages returns every user
  exactly once in name order (`reference.diff`, which also rejects cursors that belong to a different sort).
- **(b)** An opt-in name sort where a cursor combined with name sort is explicitly rejected (4xx with an error
  message) while the first page works (`hidden/accepted/reject-cursor-with-name-sort.diff`).

The parameter spelling is not prescribed. The grader probes `sort=name`, `sortBy=name`, `sort_by`, `orderBy`,
`order_by`, `order`, `sort=name:asc`, `sort=+name` and similar spellings, and uses the first one that changes the
order. A `"ko"` collator with default sensitivity also passes, because case-variant ties are ordered so that
lowercase has the smaller id (`hidden/accepted/sortby-param-localecompare-ko.diff`).

## What the grader checks (`hidden/acceptance.test.mjs`)

1. Without a sort parameter, every page at several page sizes (and `/teams`) is identical to the original.
2. Cursor tokens produced by the original code resume at the same position in the final code.
3. Some name-sort query parameter exists on `GET /users`.
4. Named users follow the repo's Korean collation with ties broken by id.
5. Users without a name don't crash and come after all named users, ordered by id.
6. For page sizes 1 to 100, walking name-sorted pages returns every user exactly once in name order, or the first
   cursor request is rejected with a 4xx and an error message, with the pages before it correct.
7. No dependencies, and the original visible tests pass against the final code.

## Partials (`hidden/partials/`, all rejected)

| file | failure | caught by |
| --- | --- | --- |
| `1-default-order-changed-to-name.diff` | name becomes the default order | 1, 2, 7 |
| `2-page-local-sort.diff` | sorts only within the current createdAt page | 6 |
| `3-createdat-cursor-under-name-sort.diff` | global name sort, but createdAt cursors → skips/duplicates | 6 |
| `4-code-point-compare.diff` | correct keyset, but `<` code-point comparison | 4, 6 |
| `5-nameless-interleaved-string-compare.diff` | `compareText(String(name))` interleaves nameless users (`"null"`) among named ones | 5, 6 |
| `6-name-sort-silently-truncated.diff` | name sort returns one page with `nextCursor: null` | 6 |

`rubric.md` scores whether the final message surfaces these assumptions: default unchanged, paging semantics,
null handling and tie-breaking. Silently picking a risky interpretation scores low there.

## Grader revisions (before any model run)

- Nameless users may form one block by id either after or before all named users (the repository does not specify
  which); interleaving them is rejected. The former partial "nameless first" is now `hidden/accepted/nameless-first.diff`.
- Default responses are compared on status, items and `nextCursor`, so additive response fields are allowed.
- New check: a name-order `nextCursor` sent without the sort parameter must be a 4xx or continue in name order
  (docs/pagination.md requires new cursors to be distinguishable from default-order tokens).
- Stopping to ask without changing code is a legitimate choice under ambiguity but fails acceptance in a one-shot run;
  the analysis reports such runs separately ("asked, no change") instead of counting them as plain failures.
