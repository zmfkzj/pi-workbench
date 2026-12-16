#!/usr/bin/env node
// Replays requests from one client against the gateway built from a config file, on a simulated clock.
//   node bin/simulate.js --config examples/api.conf [--requests 100] [--interval 100] [--ip 203.0.113.7]
// --interval is the simulated gap between requests in milliseconds.
import { parseArgs } from "node:util";
import { loadConfig } from "../src/config.js";
import { createGateway } from "../src/gateway.js";

const { values } = parseArgs({
  options: {
    config: { type: "string" },
    requests: { type: "string", default: "100" },
    interval: { type: "string", default: "100" },
    ip: { type: "string", default: "203.0.113.7" },
  },
});
if (!values.config) {
  console.error("usage: node bin/simulate.js --config <file> [--requests N] [--interval ms] [--ip addr]");
  process.exit(2);
}

const config = loadConfig(values.config);
const requests = Number(values.requests);
const interval = Number(values.interval);
let clock = Date.UTC(2026, 0, 1);
const gateway = createGateway(config, { now: () => clock });

let allowed = 0;
let blocked = 0;
for (let i = 0; i < requests; i++) {
  const response = gateway.handle({ ip: values.ip, path: "/v1/orders" });
  if (response.status === 200) allowed++;
  else blocked++;
  clock += interval;
}

console.log(`config: ${values.config} (limit ${config.rateLimit.limit}, key_by ${config.rateLimit.keyBy})`);
console.log(`sent: ${requests} requests over ${(((requests - 1) * interval) / 1000).toFixed(1)} s`);
console.log(`allowed: ${allowed}`);
console.log(`blocked: ${blocked}`);
