/**
 * One-off repair: opens every bare l.php link in roses.json and, where HMF answers with its plant list
 * (the plant has no name .0), finds a name suffix that opens and saves it as the snapshot's sourceUrl.
 * One request at a time. Resumable (progress in cache/hmf-link-check.json). Stops at the first 403/429/5xx.
 */
import fs from "node:fs";
import path from "node:path";
import { hmfFetch, persistCookies } from "../src/lib/hmf-client.ts";

const ROOT = path.join(import.meta.dirname, "..", "..");
const STATE = path.join(ROOT, "cache", "hmf-link-check.json");
const MAX_SUFFIX = 12;
const GAP_MS = 2500;
const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));
const read = (f: string) => JSON.parse(fs.readFileSync(f, "utf8"));
persistCookies(path.join(ROOT, "cache", "hmf-search-cookies.json"));

/** True if the url opens a plant page, false if HMF redirects away from it. */
async function opens(url: string): Promise<boolean> {
  const res = await hmfFetch(url, { redirect: "manual", signal: AbortSignal.timeout(30000) });
  await res.arrayBuffer();
  if (res.status >= 300 && res.status < 400) return false;
  if (!res.ok) throw new Error(`HTTP ${res.status} from ${url}`);
  return true;
}

const roses: { id: string; hmf: { url: string | null } }[] = read(path.join(ROOT, "data", "roses.json"));
const state: Record<string, boolean> = fs.existsSync(STATE) ? read(STATE) : {};
const urls = [...new Set(roses.map((r) => r.hmf.url ?? "").filter((u) => /\/l\.php\?l=2\.\d+$/.test(u)))];
const todo = urls.filter((u) => state[u] !== true);

// One request at a time.
for (const [n, url] of todo.entries()) {
  await sleep(GAP_MS);
  state[url] = await opens(url);
  fs.writeFileSync(STATE, JSON.stringify(state, null, 1));
  if (!state[url]) console.log(`does not open: ${url}`);
  if ((n + 1) % 100 === 0 || n + 1 === todo.length) console.log(`checked ${n + 1}/${todo.length}`);
}

// For each broken link, the first name suffix that opens.
for (const url of urls.filter((u) => state[u] === false)) {
  const ids = roses.filter((r) => r.hmf.url === url).map((r) => r.id).join(", ");
  let found: string | null = null;
  for (let s = 1; s <= MAX_SUFFIX && !found; s++) {
    await sleep(GAP_MS);
    if (await opens(`${url}.${s}`)) found = `${url}.${s}`;
  }
  console.log(`BROKEN ${ids} ${url} -> ${found ?? "NOTHING OPENS"}`);
  const snapshot = path.join(ROOT, "data", "hmf", `${url.split("l=")[1]}.json`);
  if (found && fs.existsSync(snapshot)) fs.writeFileSync(snapshot, JSON.stringify({ ...read(snapshot), sourceUrl: found }, null, 2) + "\n");
  else if (found) console.log(`NO SNAPSHOT ${ids}: needs an override`);
}
console.log("DONE");
