// Voice Chat control server (Cloudflare Worker).
// Needs: a KV namespace bound as VC_KV, and a secret ADMIN_PASS.
// Admin panel: https://<worker-address>/admin
//
// The app calls:
//   POST /vc/ping    {uid, name, svip}  -> {blocked, reason, add_coins, settings, app_off, notice}
//   POST /vc/report  {from, from_name, against, against_name, reason}
// Admin (password in header "x-pass"):
//   GET  /vc/admin/users            list users
//   POST /vc/admin/block   {uid, reason} / unblock {uid}
//   POST /vc/admin/coins   {uid, coins}   (+ adds / - takes coins on that ID's next ping)
//   GET  /vc/admin/log              coin history (90 days)
//   GET  /vc/admin/reports           POST /vc/admin/report_done {key}
//   GET/POST /vc/admin/settings      {win_rate, lucky_backup, app_off, notice}
//   POST /vc/token   {uid, channel}  -> {token, app_id}   (Agora voice; needs secret AGORA_CERT)
//   POST /vc/names   {uids:[...]}    -> {uid: name}

const DEFAULTS = { win_rate: 0.45, lucky_backup: 0.6, app_off: false, notice: "" };

function json(data, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { "content-type": "application/json", "access-control-allow-origin": "*" },
  });
}

// Staff roles and what each may do (owner = ID 143 does everything from the Owner Panel)
const STAFF_POWERS = {
  "Super Admin": ["block", "roles", "reports"],
  "Admin": ["block", "reports"],
  "Manager": ["block", "reports"],
  "CS": ["reports"],
  "Reseller": ["sell"],
};
const RANK = { "Super Admin": 5, "Manager": 4, "Admin": 3, "CS": 2, "Reseller": 1 };
const can_give = {
  "Super Admin": ["Admin", "Reseller", "CS", "Host", "Agency", "BD", "Agent", ""],
};

// The name "ShutUp" (in any spelling trick) belongs only to the owner's ID.
function normName(s) {
  return String(s || "").toLowerCase().replace(/[0@]/g, "o").replace(/[1!|]/g, "i")
    .replace(/3/g, "e").replace(/[$5]/g, "s").replace(/[^a-z]/g, "");
}
function reservedName(name) { return normName(name).includes("shutup"); }

async function getSettings(env) {
  const s = await env.VC_KV.get("settings", "json");
  return Object.assign({}, DEFAULTS, s || {});
}

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    const p = url.pathname.replace(/\/+$/, "");
    if (req.method === "OPTIONS") return json({});
    if (p === "/admin" || p === "") return adminPage();

    let body = {};
    if (req.method === "POST") { try { body = await req.json(); } catch (e) { body = {}; } }

    // ---------------- app ----------------
    if (p === "/vc/settings") return json(await getSettings(env));

    if (p === "/vc/ping") {
      const uid = String(body.uid || "").slice(0, 20);
      if (!uid) return json({ error: "no uid" }, 400);
      const key = "user:" + uid;
      const u = (await env.VC_KV.get(key, "json")) || { created: Date.now(), grant: 0 };
      const add = u.grant || 0;
      const take = u.take || 0;
      let nm = String(body.name || u.name || "").slice(0, 30);
      let denied = false;
      if (reservedName(nm)) {
        const owner = await env.VC_KV.get("owner");
        if (owner !== uid) { nm = "Guest" + uid.slice(-4); denied = true; }
      }
      u.name = nm;
      u.svip = body.svip || 0;
      u.last = Date.now();
      u.grant = 0;
      u.take = 0;
      if (add) u.granted = (u.granted || 0) + add;
      if (take) u.taken = (u.taken || 0) + take;
      if (body.coins !== undefined) u.coins = body.coins;
      await env.VC_KV.put(key, JSON.stringify(u));
      const s = await getSettings(env);
      return json({
        blocked: !!u.blocked, reason: u.reason || "", add_coins: add, take_coins: take,
        settings: { win_rate: s.win_rate, lucky_backup: s.lucky_backup },
        app_off: !!s.app_off, notice: s.notice || "", name_denied: denied, name: nm,
        role: u.role || "",
      });
    }

    // ---------- follow + messages (without a follow only 1 message can be sent) ----------
    if (p === "/vc/follow") {
      const a = String(body.uid || "").slice(0, 20), b = String(body.target || "").slice(0, 20);
      if (!a || !b || a === b) return json({ ok: false, error: "ID galat" }, 400);
      if (body.on === false) {
        await env.VC_KV.delete("fol:" + a + ":" + b);
        await env.VC_KV.delete("fby:" + b + ":" + a);
      } else {
        await env.VC_KV.put("fol:" + a + ":" + b, "1");
        await env.VC_KV.put("fby:" + b + ":" + a, "1");
      }
      return json({ ok: true, following: body.on !== false });
    }
    // ---------- VIBE WORLD profiles: search by ID, followers / following lists, visitors ----------
    if (p === "/vc/profile/save") {
      const uid = String(body.uid || "").slice(0, 20);
      const u = await env.VC_KV.get("user:" + uid, "json");
      if (!u) return json({ ok: false });
      u.bio = String(body.bio || "").slice(0, 120);
      u.gender = String(body.gender || "").slice(0, 10);
      u.country = String(body.country || "").slice(0, 3);
      u.level = Number(body.level || 0);
      await env.VC_KV.put("user:" + uid, JSON.stringify(u));
      return json({ ok: true });
    }
    if (p === "/vc/user") {
      const uid = String(body.uid || "").slice(0, 20), me = String(body.me || "").slice(0, 20);
      const u = await env.VC_KV.get("user:" + uid, "json");
      if (!u) return json({ found: false });
      const fol = await env.VC_KV.list({ prefix: "fby:" + uid + ":", limit: 1000 });
      const fing = await env.VC_KV.list({ prefix: "fol:" + uid + ":", limit: 1000 });
      if (me && me !== uid) {
        // visitor log with time: newest first, last 100 visits
        const mu = (await env.VC_KV.get("user:" + me, "json")) || {};
        let log = (await env.VC_KV.get("vlog:" + uid, "json")) || [];
        log = [{ id: me, name: mu.name || "", svip: mu.svip || 0, t: Date.now() }]
          .concat(log.filter((v) => !(v.id === me && Date.now() - v.t < 60000))).slice(0, 100);
        await env.VC_KV.put("vlog:" + uid, JSON.stringify(log));
      }
      if (me && me !== uid && !(await env.VC_KV.get("vis:" + uid + ":" + me))) {
        await env.VC_KV.put("vis:" + uid + ":" + me, "1", { expirationTtl: 90 * 24 * 3600 });
        u.visitors = (u.visitors || 0) + 1;
        await env.VC_KV.put("user:" + uid, JSON.stringify(u));
      }
      return json({
        found: true, uid, name: u.name || "", svip: u.svip || 0, bio: u.bio || "", role: u.role || "",
        gender: u.gender || "", country: u.country || "", level: u.level || 0,
        followers: fol.keys.length, following: fing.keys.length, visitors: u.visitors || 0,
        online: Date.now() - (u.last || 0) < 60000,
        i_follow: me ? !!(await env.VC_KV.get("fol:" + me + ":" + uid)) : false,
        follows_me: me ? !!(await env.VC_KV.get("fol:" + uid + ":" + me)) : false,
      });
    }
    if (p === "/vc/visitors") {
      const uid = String(body.uid || "").slice(0, 20);
      const log = (await env.VC_KV.get("vlog:" + uid, "json")) || [];
      const seen = Number((await env.VC_KV.get("vseen:" + uid)) || 0);
      if (body.mark_seen) await env.VC_KV.put("vseen:" + uid, String(Date.now()));
      return json({ visitors: log, new: log.filter((v) => v.t > seen).length });
    }
    if (p === "/vc/social") {
      const uid = String(body.uid || "").slice(0, 20);
      const pre = body.kind === "followers" ? "fby:" : "fol:";
      const r = await env.VC_KV.list({ prefix: pre + uid + ":", limit: 200 });
      const out = [];
      for (const k of r.keys.slice(0, 100)) {
        const id = k.name.split(":")[2];
        const u = await env.VC_KV.get("user:" + id, "json");
        out.push({ uid: id, name: (u && u.name) || "", svip: (u && u.svip) || 0 });
      }
      return json(out);
    }
    if (p === "/vc/following") {
      const f = await env.VC_KV.get("fol:" + String(body.uid) + ":" + String(body.target));
      return json({ following: !!f });
    }
    if (p === "/vc/dm/send") {
      const from = String(body.from || "").slice(0, 20), to = String(body.to || "").slice(0, 20);
      const text = String(body.text || "").trim().slice(0, 300);
      if (!from || !to || from === to || !text) return json({ ok: false, error: "ID ya message galat" });
      const me = await env.VC_KV.get("user:" + from, "json");
      if (me && me.blocked) return json({ ok: false, error: "Aap ki ID block hai" });
      const dest = await env.VC_KV.get("user:" + to, "json");
      if (!dest) return json({ ok: false, error: "Ye ID nahi mili" });
      const following = await env.VC_KV.get("fol:" + from + ":" + to);
      if (!following) {
        const ck = "dmc:" + from + ":" + to;
        const n = parseInt((await env.VC_KV.get(ck)) || "0", 10);
        if (n >= 1) return json({ ok: false, error: "Bina follow ke sirf 1 message ja sakta hai. Pehle Follow karein." });
        await env.VC_KV.put(ck, String(n + 1));
      }
      const t = Date.now();
      await env.VC_KV.put("dm:" + to + ":" + String(t).padStart(15, "0") + ":" + from,
        JSON.stringify({ from, from_name: (me && me.name) || "", text, time: t }),
        { expirationTtl: 30 * 24 * 3600 });
      return json({ ok: true });
    }
    if (p === "/vc/dm/inbox") {
      const uid = String(body.uid || "").slice(0, 20);
      const r = await env.VC_KV.list({ prefix: "dm:" + uid + ":", limit: 100 });
      const out = [];
      for (const k of r.keys.slice(-40)) {
        const v = await env.VC_KV.get(k.name, "json");
        if (v) out.push(v);
      }
      return json(out.reverse());
    }

    if (p === "/vc/token") {
      if (!env.AGORA_CERT) return json({ error: "no AGORA_CERT secret" }, 500);
      const u = await env.VC_KV.get("user:" + String(body.uid || "").slice(0, 20), "json");
      if (u && u.blocked) return json({ error: "blocked" }, 403);
      const token = await agoraToken(AGORA_APP_ID, env.AGORA_CERT,
        String(body.channel || "").slice(0, 64), Number(body.agora_uid || 0), 24 * 3600);
      return json({ token, app_id: AGORA_APP_ID });
    }

    if (p === "/vc/names") {
      const out = {};
      for (const id of (body.uids || []).slice(0, 40)) {
        const u = await env.VC_KV.get("user:" + String(id), "json");
        out[id] = u ? { name: u.name || "", svip: u.svip || 0, role: u.role || "" } : { name: "", svip: 0, role: "" };
      }
      return json(out);
    }

    if (p === "/vc/report") {
      const k = "report:" + Date.now() + ":" + Math.random().toString(36).slice(2, 6);
      await env.VC_KV.put(k, JSON.stringify({
        from: body.from, from_name: body.from_name, against: body.against,
        against_name: body.against_name, reason: String(body.reason || "").slice(0, 300),
        time: Date.now(),
      }));
      return json({ ok: true });
    }

    // ---------------- staff (Super Admin / Admin / Reseller ...) ----------------
    // each staff ID gets a 6-digit staff key from the owner; actions need uid + key
    if (p.startsWith("/vc/staff/")) {
      const me = String(body.uid || "").slice(0, 20);
      const meU = await env.VC_KV.get("user:" + me, "json");
      if (!meU || !meU.role || !STAFF_POWERS[meU.role] || !meU.staff_key
          || String(body.key || "") !== meU.staff_key)
        return json({ error: "Staff key ghalat hai ya role nahi hai" }, 401);
      const can = STAFF_POWERS[meU.role];
      const what = p.slice("/vc/staff/".length);
      const owner = await env.VC_KV.get("owner");
      const tid = String(body.target || "").slice(0, 20);
      const tKey = "user:" + tid;
      const logIt = async (act, extra) => env.VC_KV.put(
        "stafflog:" + Date.now() + ":" + Math.random().toString(36).slice(2, 6),
        JSON.stringify(Object.assign({ by: me, by_role: meU.role, act, target: tid, time: Date.now() }, extra || {})),
        { expirationTtl: 60 * 60 * 24 * 90 });

      if (what === "me") return json({ ok: true, role: meU.role, powers: can, stock: meU.stock || 0 });
      if ((what === "block" || what === "unblock") && can.includes("block")) {
        if (!tid || tid === owner || tid === "143") return json({ error: "Is ID ko block nahi kar sakte" }, 403);
        const u = (await env.VC_KV.get(tKey, "json")) || { created: Date.now() };
        if (u.role && RANK[u.role] >= RANK[meU.role]) return json({ error: "Apne barabar/upar wale ko nahi" }, 403);
        u.blocked = what === "block";
        u.reason = u.blocked ? String(body.reason || "Aap ki ID block hai") : "";
        await env.VC_KV.put(tKey, JSON.stringify(u));
        await logIt(what);
        return json({ ok: true });
      }
      if (what === "set_role" && can.includes("roles")) {
        const role = String(body.role || "");
        if (role && !(can_give[meU.role] || []).includes(role)) return json({ error: "Ye role aap nahi de sakte" }, 403);
        if (!tid || tid === owner || tid === "143") return json({ error: "Is ID ka role nahi badal sakte" }, 403);
        const u = (await env.VC_KV.get(tKey, "json")) || { created: Date.now() };
        if (u.role && RANK[u.role] >= RANK[meU.role]) return json({ error: "Apne barabar/upar wale ko nahi" }, 403);
        u.role = role;
        if (STAFF_POWERS[role]) { if (!u.staff_key) u.staff_key = String(100000 + Math.floor(Math.random() * 900000)); }
        else delete u.staff_key;
        await env.VC_KV.put(tKey, JSON.stringify(u));
        await logIt("role", { role });
        return json({ ok: true, staff_key: u.staff_key || "" });
      }
      if (what === "sell" && can.includes("sell")) {    // reseller: coins from own stock to any ID
        const n = parseInt(body.coins || 0, 10) || 0;
        if (!tid || n <= 0) return json({ error: "ID aur coins likhein" }, 400);
        if ((meU.stock || 0) < n) return json({ error: "Stock kam hai: " + (meU.stock || 0) }, 400);
        meU.stock -= n;
        await env.VC_KV.put("user:" + me, JSON.stringify(meU));
        const u = (await env.VC_KV.get(tKey, "json")) || { created: Date.now() };
        u.grant = (u.grant || 0) + n;
        await env.VC_KV.put(tKey, JSON.stringify(u));
        await env.VC_KV.put("log:" + Date.now() + ":" + Math.random().toString(36).slice(2, 6),
          JSON.stringify({ uid: tid, name: u.name || "", coins: n, by: me, time: Date.now() }),
          { expirationTtl: 60 * 60 * 24 * 90 });
        await logIt("sell", { coins: n });
        return json({ ok: true, stock: meU.stock });
      }
      if (what === "reports" && can.includes("reports")) {
        const r = await env.VC_KV.list({ prefix: "report:" });
        const out = [];
        for (const k of r.keys) { const v = await env.VC_KV.get(k.name, "json"); if (v) out.push(v); }
        out.sort((a, b) => b.time - a.time);
        return json(out.slice(0, 100));
      }
      if (what === "lookup") {
        const u = await env.VC_KV.get(tKey, "json");
        return json(u ? { found: true, name: u.name || "", role: u.role || "", blocked: !!u.blocked } : { found: false });
      }
      return json({ error: "Ye kaam aap ke role mein nahi" }, 403);
    }

    // ---------------- admin ----------------
    if (p.startsWith("/vc/admin/")) {
      if (!env.ADMIN_PASS || req.headers.get("x-pass") !== env.ADMIN_PASS)
        return json({ error: "wrong password" }, 401);
      const what = p.slice("/vc/admin/".length);

      if (what === "users") {
        const out = [];
        let cursor;
        do {
          const r = await env.VC_KV.list({ prefix: "user:", cursor });
          for (const k of r.keys) {
            const u = await env.VC_KV.get(k.name, "json");
            if (u) out.push(Object.assign({ uid: k.name.slice(5) }, u));
          }
          cursor = r.list_complete ? null : r.cursor;
        } while (cursor && out.length < 500);
        out.sort((a, b) => (b.last || 0) - (a.last || 0));
        return json(out);
      }
      if (what === "set_role") {          // CS, Manager, Reseller, Admin, Agency, Host or "" (remove)
        const key = "user:" + String(body.uid || "").slice(0, 20);
        const u = (await env.VC_KV.get(key, "json")) || { created: Date.now() };
        u.role = String(body.role || "").slice(0, 20);
        if (STAFF_POWERS[u.role]) {
          if (!u.staff_key) u.staff_key = String(100000 + Math.floor(Math.random() * 900000));
        } else delete u.staff_key;
        await env.VC_KV.put(key, JSON.stringify(u));
        return json({ ok: true, role: u.role, staff_key: u.staff_key || "" });
      }
      if (what === "reseller_stock") {      // owner gives a reseller coins to sell
        const key = "user:" + String(body.uid || "").slice(0, 20);
        const u = (await env.VC_KV.get(key, "json")) || { created: Date.now() };
        u.stock = Math.max(0, (u.stock || 0) + (parseInt(body.coins || 0, 10) || 0));
        await env.VC_KV.put(key, JSON.stringify(u));
        return json({ ok: true, stock: u.stock });
      }
      if (what === "staff") {               // everyone with a role, and their keys
        const out = [];
        let cursor;
        do {
          const r = await env.VC_KV.list({ prefix: "user:", cursor });
          for (const k of r.keys) {
            const u = await env.VC_KV.get(k.name, "json");
            if (u && u.role) out.push({ uid: k.name.slice(5), name: u.name || "", role: u.role,
                                         staff_key: u.staff_key || "", stock: u.stock || 0 });
          }
          cursor = r.list_complete ? null : r.cursor;
        } while (cursor);
        return json(out);
      }
      if (what === "claim_owner") {
        // the owner's ID is always 143 (the app switches to 143 right after this)
        await env.VC_KV.put("owner", "143");
        const u = (await env.VC_KV.get("user:143", "json")) || { created: Date.now() };
        u.name = "ShutUp"; u.role = "Owner"; u.blocked = false;
        await env.VC_KV.put("user:143", JSON.stringify(u));
        return json({ ok: true });
      }
      if (what === "block" || what === "unblock") {
        const key = "user:" + body.uid;
        const u = (await env.VC_KV.get(key, "json")) || { created: Date.now() };
        u.blocked = what === "block";
        u.reason = what === "block" ? String(body.reason || "Aap ki ID block hai") : "";
        await env.VC_KV.put(key, JSON.stringify(u));
        return json({ ok: true });
      }
      if (what === "coins") {
        const key = "user:" + body.uid;
        const u = (await env.VC_KV.get(key, "json")) || { created: Date.now() };
        const n = parseInt(body.coins || 0, 10) || 0;
        if (n > 0) u.grant = (u.grant || 0) + n;
        if (n < 0) u.take = (u.take || 0) + (-n);
        await env.VC_KV.put(key, JSON.stringify(u));
        await env.VC_KV.put("log:" + Date.now() + ":" + Math.random().toString(36).slice(2, 6),
          JSON.stringify({ uid: String(body.uid), name: u.name || "", coins: n, time: Date.now() }),
          { expirationTtl: 60 * 60 * 24 * 90 });
        return json({ ok: true, waiting: u.grant || 0, taking: u.take || 0 });
      }
      if (what === "log") {
        const r = await env.VC_KV.list({ prefix: "log:" });
        const out = [];
        for (const k of r.keys.slice(-200)) {
          const v = await env.VC_KV.get(k.name, "json");
          if (v) out.push(v);
        }
        out.sort((a, b) => b.time - a.time);
        return json(out);
      }
      if (what === "reports") {
        const r = await env.VC_KV.list({ prefix: "report:" });
        const out = [];
        for (const k of r.keys) {
          const v = await env.VC_KV.get(k.name, "json");
          if (v) out.push(Object.assign({ key: k.name }, v));
        }
        out.sort((a, b) => b.time - a.time);
        return json(out);
      }
      if (what === "report_done") {
        await env.VC_KV.delete(String(body.key || ""));
        return json({ ok: true });
      }
      if (what === "settings") {
        if (req.method === "POST") {
          const s = await getSettings(env);
          for (const k of ["win_rate", "lucky_backup"])
            if (body[k] !== undefined) s[k] = Math.min(1, Math.max(0, parseFloat(body[k])));
          if (body.app_off !== undefined) s.app_off = !!body.app_off;
          if (body.notice !== undefined) s.notice = String(body.notice).slice(0, 300);
          await env.VC_KV.put("settings", JSON.stringify(s));
        }
        return json(await getSettings(env));
      }
    }
    return json({ error: "not found" }, 404);
  },
};

// The admin page itself lives on GitHub (server/admin.html), so a new panel
// design never needs this code to be pasted again.
const ADMIN_URL = "https://raw.githubusercontent.com/hness028-blip/Voice-chat-app/main/server/admin.html";

async function adminPage() {
  let html = "<h2>Admin page load nahi hua. Thori der baad dobara kholein.</h2>";
  try {
    const r = await fetch(ADMIN_URL, { cf: { cacheTtl: 60 } });
    if (r.ok) html = await r.text();
  } catch (e) {}
  return new Response(html, { headers: { "content-type": "text/html; charset=utf-8" } });
}

// ---------------- Agora AccessToken2 (RTC) ----------------
const AGORA_APP_ID = "c9f3ba0fb7904dbc95249f297f237b20";

function u16(n) { return [n & 255, (n >> 8) & 255]; }
function u32(n) { return [n & 255, (n >> 8) & 255, (n >> 16) & 255, (n >>> 24) & 255]; }
function str(b) { return [...u16(b.length), ...b]; }
const enc = (s) => [...new TextEncoder().encode(s)];

async function hmac(keyBytes, msgBytes) {
  const k = await crypto.subtle.importKey("raw", new Uint8Array(keyBytes),
    { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return [...new Uint8Array(await crypto.subtle.sign("HMAC", k, new Uint8Array(msgBytes)))];
}

async function deflate(bytes) {
  const cs = new CompressionStream("deflate");
  const w = cs.writable.getWriter();
  w.write(new Uint8Array(bytes)); w.close();
  return [...new Uint8Array(await new Response(cs.readable).arrayBuffer())];
}

async function agoraToken(appId, appCert, channel, uid, ttl) {
  const issue = Math.floor(Date.now() / 1000);
  const salt = 1 + Math.floor(Math.random() * 99999998);
  const exp = ttl;
  // RTC service: join, publish audio, publish video, publish data
  const privs = [[1, exp], [2, exp], [3, exp], [4, exp]];
  const service = [...u16(1), ...u16(privs.length),
    ...privs.flatMap(([k, v]) => [...u16(k), ...u32(v)]),
    ...str(enc(channel)), ...str(enc(uid ? String(uid) : ""))];
  const info = [...str(enc(appId)), ...u32(issue), ...u32(exp), ...u32(salt), ...u16(1), ...service];
  let key = await hmac(u32(issue), enc(appCert));
  key = await hmac(u32(salt), key);
  const sig = await hmac(key, info);
  const packed = await deflate([...str(sig), ...info]);
  let bin = "";
  for (const b of packed) bin += String.fromCharCode(b);
  return "007" + btoa(bin);
}
