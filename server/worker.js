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

const DEFAULTS = { win_rate: 0.45, lucky_backup: 0.6, app_off: false, notice: "" };

function json(data, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { "content-type": "application/json", "access-control-allow-origin": "*" },
  });
}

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
      u.name = String(body.name || u.name || "").slice(0, 30);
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
        app_off: !!s.app_off, notice: s.notice || "",
      });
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
