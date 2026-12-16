# Pagination of `GET /users`

`GET /users` uses keyset (cursor) pagination, not offsets. Each page ends with `nextCursor`, an opaque token
for "just after the last item of this page"; passing it back as `cursor` returns the next page. Because
the position is a key and not an offset, users added or removed between requests do not cause skipped or
repeated entries.

## Default order is a compatibility contract

The default order is `createdAt` ascending, then `id` ascending.

The sync client (`directory-sync`, run by the identity team every 15 minutes) walks the whole listing,
**persists the last `nextCursor` it received**, and resumes from that token on its next run — sometimes
weeks later after an outage. Therefore:

- The default order of `GET /users` (no extra parameters) must not change.
- Every token issued so far must keep working and must resume at the same position. Do not change what an
  existing token means; if a new kind of cursor is ever needed, it must be distinguishable from the
  current `{ c, i }` tokens.

Changing either of these silently breaks the sync for existing deployments; there is no way to roll the
client tokens forward.

## Token format

`base64url(JSON.stringify({ c: createdAt, i: id }))` of the last item on the page (`src/cursor.js`).
Clients must treat tokens as opaque. Tokens that do not decode are rejected with 400.
