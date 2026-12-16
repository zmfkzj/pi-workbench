# user-directory

Read-only user directory used by the operations console and by the nightly sync client.
Data comes from a JSON snapshot (`data/users.json`); there are no dependencies.

```bash
node bin/users.js "/users?limit=5"
node bin/users.js "/teams"
npm test
```

## API

All routes are `GET`. Responses are JSON; client errors are `400 { "error": "..." }`.
Unknown query parameters are rejected with 400.

### `GET /users`

| parameter | meaning |
| --- | --- |
| `limit` | page size, 1–100 (default 20) |
| `cursor` | `nextCursor` from the previous page |

Response: `{ "items": [User], "nextCursor": string | null }`. `nextCursor` is `null` on the last page.
`User` is `{ id, name, email, team, createdAt }`; `name` is `null` for service accounts and some legacy imports.

Users are listed oldest first (`createdAt`, then `id`). Paging and the cursor format are described in
[docs/pagination.md](docs/pagination.md) — read it before changing anything in `src/users.js` or `src/cursor.js`.

### `GET /teams`

Response: `{ "items": [{ id, name, members }] }`, ordered by team name.

## Text ordering

Anything ordered by a human-readable name uses `compareText` / `sortByText` from `src/collate.js`
(Korean collation: Hangul before Latin, case- and accent-insensitive, numeric digit runs).

## Layout

- `src/handler.js` — routing, query parsing, error → status mapping
- `src/users.js` — user listing and pagination
- `src/cursor.js` — cursor token encoding
- `src/teams.js` — team listing
- `src/collate.js` — shared text comparator
- `src/store.js` — snapshot loading
