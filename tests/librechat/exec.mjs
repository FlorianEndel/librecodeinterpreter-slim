// Drives the running API with LibreChat's own execute_code tool
// (@librechat/agents), the way an agent run would: upload a CSV, chart it
// and write an .xlsx, download the .xlsx, then read it in a follow-up call.
// Configured like LibreChat: base URL from LIBRECHAT_CODE_BASEURL, and
// either the key as X-API-Key or, with JWT_PRIVATE_KEY set, a Bearer JWT
// signed the way LibreChat's JWT mode does (packages/api/src/auth/codeapi.ts).
// Usage: API_BASE=http://127.0.0.1:8000 API_KEY=... node exec.mjs
//        API_BASE=... JWT_PRIVATE_KEY="$(cat ed25519.pem)" node exec.mjs
import assert from "node:assert/strict";
import { createPrivateKey, randomUUID, sign } from "node:crypto";
import { createCodeExecutionTool } from "@librechat/agents";

const base = (process.env.API_BASE ?? "http://127.0.0.1:8000").replace(/\/$/, "");
const { API_KEY: key, JWT_PRIVATE_KEY: pem } = process.env;
assert.ok(key || pem, "API_KEY or JWT_PRIVATE_KEY is required");

function mintJwt() {
  const b64 = (v) =>
    (Buffer.isBuffer(v) ? v : Buffer.from(JSON.stringify(v))).toString("base64url");
  const now = Math.floor(Date.now() / 1000);
  const claims = { iss: "librechat", aud: "codeapi", sub: "check", jti: randomUUID() };
  Object.assign(claims, { iat: now, nbf: now, exp: now + 300 });
  const input = `${b64({ alg: "EdDSA", typ: "JWT" })}.${b64(claims)}`;
  return `${input}.${b64(sign(null, Buffer.from(input), createPrivateKey(pem)))}`;
}

const auth = pem ? { Authorization: `Bearer ${mintJwt()}` } : { "X-API-Key": key };
console.log(`auth: ${pem ? "JWT" : "API key"}`);
process.env.LIBRECHAT_CODE_BASEURL = base;
const tool = createCodeExecutionTool({ authHeaders: auth });

let callId = 0;
async function run(code, { lang = "py", session_id, files } = {}) {
  const msg = await tool.invoke({
    id: `call_${++callId}`,
    name: "execute_code",
    type: "tool_call",
    args: { lang, code },
    session_id,
    _injected_files: files,
  });
  return { text: String(msg.content), artifact: msg.artifact ?? {} };
}

// 1. Upload a CSV like LibreChat's file upload does.
const form = new FormData();
form.append("entity_id", "librechat-check");
form.append("file", new Blob(["month,sales\nJan,3\nFeb,5\nMar,8\n"]), "sales.csv");
const up = await fetch(`${base}/upload`, { method: "POST", headers: auth, body: form });
assert.equal(up.status, 200, await up.clone().text());
const upload = await up.json();
const csv = {
  session_id: upload.session_id,
  id: upload.files[0].fileId,
  name: upload.files[0].filename,
};

// 2. Chart it and write an .xlsx.
const first = await run(
  `import pandas as pd, matplotlib
matplotlib.use("Agg")
df = pd.read_csv("/mnt/data/sales.csv")
df.plot(x="month", y="sales").get_figure().savefig("/mnt/data/sales.png")
df.to_excel("/mnt/data/sales.xlsx", index=False)
print("total", df.sales.sum())`,
  { files: [csv] },
);
assert.match(first.text, /total 16/, first.text);
const names = (first.artifact.files ?? []).map((f) => f.name);
assert.ok(names.includes("sales.png") && names.includes("sales.xlsx"), names.join());

// 3. Download the .xlsx like LibreChat's API does.
const xlsx = first.artifact.files.find((f) => f.name === "sales.xlsx");
const dl = await fetch(`${base}/download/${first.artifact.session_id}/${xlsx.id}`, {
  headers: auth,
});
assert.equal(dl.status, 200);
const bytes = new Uint8Array(await dl.arrayBuffer());
assert.equal(String.fromCharCode(bytes[0], bytes[1]), "PK", "xlsx is a zip file");

// 4. Follow-up call reads the generated file back.
const refs = first.artifact.files.map((f) => ({
  session_id: first.artifact.session_id,
  id: f.id,
  name: f.name,
}));
const second = await run(
  `import pandas as pd
print("rows", len(pd.read_excel("/mnt/data/sales.xlsx")))`,
  { session_id: first.artifact.session_id, files: refs },
);
assert.match(second.text, /rows 3/, second.text);

// 5. bash works; a wrong key is refused.
const bash = await run('echo "bash $((6 * 7))"', { lang: "bash" });
assert.match(bash.text, /bash 42/, bash.text);
const bad = createCodeExecutionTool({
  baseUrl: base,
  authHeaders: { "x-api-key": "wrong" },
});
await assert.rejects(bad.invoke({ lang: "py", code: "print(1)" }));

console.log("LibreChat client check passed");
