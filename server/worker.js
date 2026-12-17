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
//   POST /vc/admin/coins   {uid, coins}   (adds coins to that ID on its next ping)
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
    if (p === "/admin" || p === "") return new Response(ADMIN_HTML, {
      headers: { "content-type": "text/html; charset=utf-8" } });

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
      u.name = String(body.name || u.name || "").slice(0, 30);
      u.svip = body.svip || 0;
      u.last = Date.now();
      u.grant = 0;
      if (add) u.granted = (u.granted || 0) + add;
      await env.VC_KV.put(key, JSON.stringify(u));
      const s = await getSettings(env);
      return json({
        blocked: !!u.blocked, reason: u.reason || "", add_coins: add,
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
        u.grant = (u.grant || 0) + Math.max(0, parseInt(body.coins || 0, 10));
        await env.VC_KV.put(key, JSON.stringify(u));
        return json({ ok: true, waiting: u.grant });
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

const ADMIN_HTML = `<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Voice Chat Admin</title>
<style>
body{margin:0;font-family:system-ui,sans-serif;background:#fff6fa;color:#3a3550}
.wrap{max-width:680px;margin:auto;padding:14px}h1{color:#ff7aa8}
.card{background:#fff;border-radius:16px;padding:12px;margin:10px 0;box-shadow:0 2px 10px #e7d3e033}
input,textarea{width:100%;box-sizing:border-box;border:1px solid #f0d5e2;border-radius:10px;padding:10px;font-size:15px}
button{background:#ff7aa8;color:#fff;border:0;border-radius:10px;padding:9px 13px;font-size:14px;margin:4px 4px 0 0}
button.red{background:#ff6b73}button.green{background:#3fc7a6}button.blue{background:#8e7cff}
.row{display:flex;gap:8px}.row input{flex:1}.muted{color:#8a85a0;font-size:13px}
.tag{padding:2px 8px;border-radius:8px;font-size:12px;color:#fff}.b{background:#ff6b73}.o{background:#3fc7a6}
</style></head><body><div class="wrap"><h1>Voice Chat Admin</h1>
<div class="card" id="login"><div class="muted">Admin password</div>
<div class="row"><input id="pass" type="password"><button onclick="login()">Kholo</button></div><div id="err" class="muted"></div></div>
<div id="panel" style="display:none">
<div class="card"><b>Jaldi kaam (ID se)</b>
<div class="row" style="margin-top:8px"><input id="uid" placeholder="User ID"></div>
<div class="row"><input id="reason" placeholder="Block ki wajah (optional)"></div>
<button class="red" onclick="block(val('uid'),val('reason'))">Block</button>
<button class="green" onclick="unblock(val('uid'))">Unblock</button>
<div class="row" style="margin-top:8px"><input id="coins" type="number" placeholder="Kitne coins"></div>
<button class="blue" onclick="coins()">Coins daalo</button>
<div class="muted">Block aur coins app ke agle check par lag jate hain (kuch second).</div></div>
<div class="card"><b>Settings</b>
<div class="muted">Games mein jeetne ka chance (0 - 1)</div><input id="win">
<div class="muted">Lucky gift backup (0 - 1, kitna hissa wapas)</div><input id="lucky">
<div class="muted">Sab ko notice</div><textarea id="notice" rows="2"></textarea>
<label><input type="checkbox" id="off" style="width:auto"> App sab ke liye band</label><br>
<button onclick="saveS()">Save</button></div>
<div class="card"><b>Complaints</b><div id="reports" class="muted">...</div></div>
<div class="card"><b>Users</b> <button class="blue" onclick="loadU()">Refresh</button><div id="users"></div></div>
</div></div><script>
let P="";const val=i=>document.getElementById(i).value.trim();
async function api(w,b){const r=await fetch("/vc/admin/"+w,{method:b?"POST":"GET",headers:{"x-pass":P,"content-type":"application/json"},body:b?JSON.stringify(b):undefined});if(r.status==401)throw"Password galat";return r.json();}
async function login(){P=val("pass");try{await loadS();document.getElementById("login").style.display="none";document.getElementById("panel").style.display="block";loadU();loadR();}catch(e){document.getElementById("err").textContent=e;}}
async function loadS(){const s=await api("settings");win.value=s.win_rate;lucky.value=s.lucky_backup;notice.value=s.notice||"";off.checked=!!s.app_off;}
async function saveS(){await api("settings",{win_rate:val("win"),lucky_backup:val("lucky"),notice:notice.value,app_off:off.checked});alert("Save ho gaya");}
async function block(u,r){if(!u)return alert("ID likho");await api("block",{uid:u,reason:r});loadU();}
async function unblock(u){if(!u)return alert("ID likho");await api("unblock",{uid:u});loadU();}
async function coins(){const u=val("uid"),c=val("coins");if(!u||!c)return alert("ID aur coins likho");const r=await api("coins",{uid:u,coins:c});alert(c+" coins "+u+" ko milenge");}
async function loadU(){const us=await api("users");users.innerHTML=us.map(u=>'<div style="padding:8px 0;border-bottom:1px solid #f5e3ec"><b>'+esc(u.name||"-")+'</b> ID '+u.uid+' SVIP'+(u.svip||0)+' <span class="tag '+(u.blocked?'b">blocked':'o">ok')+'</span><br><span class="muted">last: '+(u.last?new Date(u.last).toLocaleString():"-")+'</span><br>'+(u.blocked?'<button class="green" onclick="unblock(\\''+u.uid+'\\')">Unblock</button>':'<button class="red" onclick="block(\\''+u.uid+'\\',\\'\\')">Block</button>')+'</div>').join("")||"Koi user nahi";}
async function loadR(){const rs=await api("reports");reports.innerHTML=rs.map(r=>'<div style="padding:8px 0;border-bottom:1px solid #f5e3ec"><b>'+esc(r.against_name||"")+'</b> (ID '+esc(r.against)+') ke khilaf, '+esc(r.from_name||"")+' ne: '+esc(r.reason)+'<br><button class="red" onclick="block(\\''+esc(r.against)+'\\',\\'Complaint\\');done(\\''+r.key+'\\')">Block</button><button class="blue" onclick="done(\\''+r.key+'\\')">Theek hai, hatao</button></div>').join("")||"Koi complaint nahi";}
async function done(k){await api("report_done",{key:k});loadR();}
function esc(s){return String(s==null?"":s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"})[c]);}
setInterval(()=>{if(P){loadR();}},15000);
</script></body></html>`;
