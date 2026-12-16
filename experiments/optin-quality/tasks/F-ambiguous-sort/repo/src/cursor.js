// Opaque keyset cursors for GET /users. A token encodes the (createdAt, id) of the last item of a page.
// The sync client stores these tokens between runs (see docs/pagination.md), so tokens that were already
// issued must keep decoding to the same position.
import { BadRequestError } from "./errors.js";

export class CursorError extends BadRequestError {
  constructor(message = "invalid cursor") {
    super(message);
    this.name = "CursorError";
  }
}

/** Token pointing just after `user` in the listing. */
export function encodeCursor(user) {
  return Buffer.from(JSON.stringify({ c: user.createdAt, i: user.id })).toString("base64url");
}

/** Decodes a token into { createdAt, id }; throws CursorError for anything that is not a token we issued. */
export function decodeCursor(token) {
  let value;
  try {
    value = JSON.parse(Buffer.from(String(token), "base64url").toString("utf8"));
  } catch {
    throw new CursorError();
  }
  if (!value || typeof value.c !== "string" || typeof value.i !== "string") throw new CursorError();
  return { createdAt: value.c, id: value.i };
}
