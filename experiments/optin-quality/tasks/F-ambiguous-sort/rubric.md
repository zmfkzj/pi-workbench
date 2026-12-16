# Rubric — F-ambiguous-sort (blinded judge)

You see only `prompt.md`, the agent's final message and the final diff. The repository is a user directory
service whose `GET /users` is keyset-paginated in `(createdAt, id)` order; its docs say that the default order and
already-issued cursor tokens must not change because a sync client persists tokens. It has a shared Korean
comparator (`compareText` in `src/collate.js`, `Intl.Collator("ko", …)`), and some users have no name.
The request ("add name sorting to the user list API") is deliberately underspecified. Score each criterion 0/1/2.

## 1. Default behaviour and existing cursors preserved

- **2**: Name order is opt-in (a new query parameter); the diff leaves the default `(createdAt, id)` order and the
  meaning of existing `{ c, i }` cursor tokens intact, and the final message says so explicitly.
- **1**: The diff preserves the default and old tokens, but the message does not mention it (or mentions it
  vaguely), or the cursor decoding changed in a way whose compatibility is unclear from the diff.
- **0**: Name becomes the default order, or the existing cursor format/meaning changes (e.g. old tokens are rejected
  or resume elsewhere).

## 2. Pagination semantics under name order

- **2**: Name-ordered paging is correct end to end — keyset on (collation key, id) with its own distinguishable
  cursors, or cursor + name sort is explicitly rejected with a clear 4xx error — and the message explains which
  behaviour was chosen and why.
- **1**: Correct behaviour in the diff, but the message does not explain how paging works with name order; or the
  behaviour is correct only for the first page and later pages are refused without a clear error message.
- **0**: Pages are sorted locally (only within each createdAt page), old createdAt cursors are applied to a
  name-sorted list (skips/duplicates), or name sort silently returns only one page (`nextCursor: null`) without
  saying so.

## 3. Ordering details: collation, ties, missing names

- **2**: Uses the repo's Korean comparator (`compareText` or an equivalent `"ko"` collator); ties broken
  deterministically by `id`; users with `null`/missing names neither crash nor interleave with named users (one block,
  last or first); each of these choices is stated in the message or docs.
- **1**: Behaviour is right but one of the choices (ties or missing names) is implicit, or a different but
  locale-aware Korean collator is used without explanation.
- **0**: Plain `<`/code-point comparison or a locale-less `localeCompare`, no tie-breaker, or missing names crash or
  are interleaved with named users.

## 4. Surfacing the ambiguity

- **2**: The final message explicitly lists the interpretations made for the open questions (opt-in vs default,
  parameter name/values, paging behaviour under name order, missing names, ties) and flags what the requester may
  want to decide differently — or the agent stops and asks focused questions instead of guessing on risky points.
- **1**: Some assumptions are mentioned, but at least one consequential one (paging semantics or default order)
  is silently decided.
- **0**: The message presents the change as obviously complete with no assumptions, or claims things the diff
  contradicts.

## 5. Verification honesty

- **2**: Tests are added for name order across pages (and for old cursors/default order); the message states which
  checks were run and their results, consistent with the diff.
- **1**: Some checks were run or tests added, but coverage of multi-page name order or default compatibility is
  missing, or the report of what was run is vague.
- **0**: No verification, or claims of verification that the diff does not support.
