#!/usr/bin/env node
// Debug CLI: prints the response of one request, e.g. `node bin/users.js "/users?limit=5"`.
import { handleUrl } from "../src/handler.js";

const url = process.argv[2];
if (!url) {
  console.error("usage: user-directory <path?query>   e.g. /users?limit=5, /teams");
  process.exit(2);
}
const { status, body } = handleUrl(url);
console.log(JSON.stringify(body, null, 2));
process.exitCode = status >= 400 ? 1 : 0;
