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

const ADMIN_HTML = `<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Voice Chat Admin</title>
<style>
*{box-sizing:border-box}
body{margin:0;font-family:system-ui,-apple-system,sans-serif;background:#f2f6fd;color:#1f2a44}
.top{background:linear-gradient(135deg,#2973e6,#0db3bf);color:#fff;padding:18px 16px 54px}
.top h1{margin:0;font-size:22px}.top .sub{opacity:.85;font-size:13px;margin-top:2px}
.wrap{max-width:720px;margin:-40px auto 30px;padding:0 12px}
.card{background:#fff;border-radius:18px;padding:14px;margin:10px 0;box-shadow:0 4px 18px #2973e614}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}
.stat{background:#fff;border-radius:16px;padding:12px 8px;text-align:center;box-shadow:0 4px 18px #2973e614}
.stat b{display:block;font-size:22px;color:#2973e6}.stat span{font-size:12px;color:#6b7590}
.tabs{display:flex;gap:6px;overflow-x:auto;margin:12px 0 4px}
.tabs button{background:#fff;color:#1f2a44;box-shadow:0 2px 8px #2973e614;white-space:nowrap}
.tabs button.on{background:#2973e6;color:#fff}
input,textarea,select{width:100%;border:1px solid #d6e1f5;border-radius:12px;padding:11px;font-size:15px;background:#fbfdff}
button{background:#2973e6;color:#fff;border:0;border-radius:12px;padding:10px 14px;font-size:14px;margin:4px 4px 0 0;cursor:pointer}
button.red{background:#e5484d}button.green{background:#12a16b}button.gold{background:#f0a20a}button.gray{background:#8a94ab}
.row{display:flex;gap:8px;align-items:center}.row>*{flex:1}
.muted{color:#6b7590;font-size:13px}.lbl{font-size:13px;color:#6b7590;margin:10px 0 4px}
.tag{padding:2px 9px;border-radius:9px;font-size:12px;color:#fff;margin-left:4px}
.t-b{background:#e5484d}.t-o{background:#12a16b}.t-on{background:#0db3bf}.t-v{background:#f0a20a}
.item{padding:10px 0;border-bottom:1px solid #edf2fa}.item:last-child{border:0}
.big{font-size:18px;font-weight:700}
.toast{position:fixed;left:50%;bottom:24px;transform:translateX(-50%);background:#1f2a44;color:#fff;padding:10px 18px;border-radius:20px;font-size:14px;display:none}
input[type=range]{padding:0}
.sw{display:flex;align-items:center;gap:10px;margin-top:10px}.sw input{width:auto;transform:scale(1.4)}
</style></head><body>
<div class="top"><h1>Voice Chat Admin</h1><div class="sub">ShutUp control panel</div></div>
<div class="wrap">
<div class="card" id="login"><div class="lbl">Admin password</div>
<div class="row"><input id="pass" type="password" placeholder="Password"><button id="loginBtn" style="flex:0">Kholo</button></div>
<div id="err" class="muted"></div></div>

<div id="panel" style="display:none">
<div class="stats">
<div class="stat"><b id="sUsers">0</b><span>Users</span></div>
<div class="stat"><b id="sOnline">0</b><span>Online</span></div>
<div class="stat"><b id="sBlocked">0</b><span>Blocked</span></div>
<div class="stat"><b id="sReports">0</b><span>Complaints</span></div>
</div>
<div class="tabs" id="tabs">
<button data-tab="quick" class="on">Jaldi kaam</button><button data-tab="users">Users</button>
<button data-tab="reports">Complaints</button><button data-tab="log">Coins history</button>
<button data-tab="settings">Settings</button></div>

<div class="card tab" id="t-quick"><div class="big">ID se kaam</div>
<div class="lbl">User ID</div><input id="qUid" inputmode="numeric" placeholder="Jaise 482913">
<div id="qInfo" class="muted" style="margin-top:6px"></div>
<div class="lbl">Coins (plus daalne ke liye, minus wapas lene ke liye: -5000)</div>
<div class="row"><input id="qCoins" type="number" placeholder="50000"></div>
<div><button class="gold" data-coins="10000">+10K</button><button class="gold" data-coins="50000">+50K</button>
<button class="gold" data-coins="100000">+100K</button><button class="gold" data-coins="500000">+500K</button></div>
<button id="qCoinBtn">Coins bhejo</button>
<div class="lbl">Block ki wajah (optional)</div><input id="qReason" placeholder="Gaali, fraud ...">
<button class="red" id="qBlock">Block</button><button class="green" id="qUnblock">Unblock</button>
<div class="muted" style="margin-top:8px">App har 8 second mein server se poochti hai, is liye block aur coins kuch second mein lag jate hain.</div></div>

<div class="card tab" id="t-users" style="display:none">
<div class="row"><input id="search" placeholder="Naam ya ID dhoondo"><button id="refU" style="flex:0">Refresh</button></div>
<div class="row" style="margin-top:6px"><select id="filter"><option value="all">Sab</option><option value="online">Online</option><option value="blocked">Blocked</option><option value="svip">SVIP</option></select></div>
<div id="users" style="margin-top:6px"></div></div>

<div class="card tab" id="t-reports" style="display:none"><div class="big">Complaints</div><div id="reports" class="muted">...</div></div>

<div class="card tab" id="t-log" style="display:none"><div class="big">Coins history</div><div id="log" class="muted">...</div></div>

<div class="card tab" id="t-settings" style="display:none"><div class="big">Settings</div>
<div class="lbl">Games mein jeetne ka chance: <b id="winV"></b>%</div><input id="win" type="range" min="0" max="100">
<div class="lbl">Lucky gift backup (kitna hissa wapas): <b id="luckyV"></b>%</div><input id="lucky" type="range" min="0" max="100">
<div class="lbl">Sab users ko notice</div><textarea id="notice" rows="2" placeholder="Jaise: Aaj raat 9 baje event hai!"></textarea>
<div class="sw"><input type="checkbox" id="off"><label for="off">App sab ke liye band (maintenance)</label></div>
<button id="saveS">Save</button></div>
</div></div>
<div class="toast" id="toast"></div>
<script>
var P = "", USERS = [], REPORTS = [];
function $(i){return document.getElementById(i);}
function esc(s){return String(s==null?"":s).replace(/[&<>"']/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c];});}
function fmt(n){n=Number(n||0);return n.toLocaleString();}
function ago(t){if(!t)return "-";var s=Math.floor((Date.now()-t)/1000);if(s<60)return s+" sec pehle";if(s<3600)return Math.floor(s/60)+" min pehle";if(s<86400)return Math.floor(s/3600)+" ghante pehle";return Math.floor(s/86400)+" din pehle";}
function online(u){return u.last && Date.now()-u.last < 30000;}
function toast(m){var t=$("toast");t.textContent=m;t.style.display="block";clearTimeout(t._h);t._h=setTimeout(function(){t.style.display="none";},2200);}
async function api(w,b){var r=await fetch("/vc/admin/"+w,{method:b?"POST":"GET",headers:{"x-pass":P,"content-type":"application/json"},body:b?JSON.stringify(b):undefined});if(r.status==401)throw "Password galat hai";return r.json();}

async function login(){P=$("pass").value.trim();try{await loadS();try{localStorage.setItem("vcp",P);}catch(e){}
$("login").style.display="none";$("panel").style.display="block";loadAll();}catch(e){$("err").textContent=e;}}
$("loginBtn").onclick=login;$("pass").onkeydown=function(e){if(e.key=="Enter")login();};
try{var sp=localStorage.getItem("vcp");if(sp){$("pass").value=sp;login();}}catch(e){}

function loadAll(){loadU();loadR();loadL();}
$("tabs").onclick=function(e){var t=e.target.getAttribute("data-tab");if(!t)return;
[].forEach.call(document.querySelectorAll(".tabs button"),function(b){b.classList.toggle("on",b===e.target);});
[].forEach.call(document.querySelectorAll(".tab"),function(c){c.style.display=c.id=="t-"+t?"block":"none";});
if(t=="users")loadU();if(t=="reports")loadR();if(t=="log")loadL();};

async function loadS(){var s=await api("settings");$("win").value=Math.round(s.win_rate*100);$("lucky").value=Math.round(s.lucky_backup*100);
$("notice").value=s.notice||"";$("off").checked=!!s.app_off;showR();}
function showR(){$("winV").textContent=$("win").value;$("luckyV").textContent=$("lucky").value;}
$("win").oninput=showR;$("lucky").oninput=showR;
$("saveS").onclick=async function(){await api("settings",{win_rate:$("win").value/100,lucky_backup:$("lucky").value/100,notice:$("notice").value,app_off:$("off").checked});toast("Settings save ho gayi");};

async function sendCoins(uid,c){c=parseInt(c,10);if(!uid||!c)return toast("ID aur coins likho");
if(Math.abs(c)>=1000000&&!confirm(fmt(c)+" coins ID "+uid+" ko? Pakka?"))return;
await api("coins",{uid:uid,coins:c});toast((c>0?"+":"")+fmt(c)+" coins ID "+uid+" ko bhej diye");loadU();loadL();}
async function block(uid,r){if(!uid)return toast("ID likho");await api("block",{uid:uid,reason:r||""});toast("ID "+uid+" block");loadU();}
async function unblock(uid){if(!uid)return toast("ID likho");await api("unblock",{uid:uid});toast("ID "+uid+" unblock");loadU();}

$("qCoinBtn").onclick=function(){sendCoins($("qUid").value.trim(),$("qCoins").value);};
document.querySelectorAll("[data-coins]").forEach(function(b){b.onclick=function(){$("qCoins").value=b.getAttribute("data-coins");};});
$("qBlock").onclick=function(){block($("qUid").value.trim(),$("qReason").value);};
$("qUnblock").onclick=function(){unblock($("qUid").value.trim());};
$("qUid").oninput=function(){var id=$("qUid").value.trim();var u=USERS.find(function(x){return x.uid==id;});
$("qInfo").innerHTML=u?("<b>"+esc(u.name||"-")+"</b> | SVIP"+(u.svip||0)+" | coins "+fmt(u.coins)+" | "+(u.blocked?"blocked":"ok")+" | "+ago(u.last)):(id?"Ye ID abhi tak server par nahi aayi":"");};

async function loadU(){USERS=await api("users");
$("sUsers").textContent=USERS.length;$("sOnline").textContent=USERS.filter(online).length;$("sBlocked").textContent=USERS.filter(function(u){return u.blocked;}).length;drawU();}
function drawU(){var q=$("search").value.trim().toLowerCase(),f=$("filter").value;
var list=USERS.filter(function(u){if(q&&(u.uid+" "+(u.name||"")).toLowerCase().indexOf(q)<0)return false;
if(f=="online")return online(u);if(f=="blocked")return u.blocked;if(f=="svip")return (u.svip||0)>0;return true;});
$("users").innerHTML=list.slice(0,300).map(function(u){return '<div class="item"><b>'+esc(u.name||"-")+'</b> <span class="muted">ID '+esc(u.uid)+'</span>'+
(u.svip?'<span class="tag t-v">SVIP'+u.svip+'</span>':'')+(online(u)?'<span class="tag t-on">online</span>':'')+'<span class="tag '+(u.blocked?'t-b">blocked':'t-o">ok')+'</span>'+
'<div class="muted">Coins: '+fmt(u.coins)+' | diye: '+fmt(u.granted)+' | liye: '+fmt(u.taken)+' | '+ago(u.last)+(u.blocked&&u.reason?' | wajah: '+esc(u.reason):'')+'</div>'+
'<div class="row" style="margin-top:6px"><input type="number" placeholder="coins (+/-)" data-in="'+esc(u.uid)+'"><button class="gold" style="flex:0" data-act="coins" data-uid="'+esc(u.uid)+'">Bhejo</button></div>'+
(u.blocked?'<button class="green" data-act="unblock" data-uid="'+esc(u.uid)+'">Unblock</button>':'<button class="red" data-act="block" data-uid="'+esc(u.uid)+'">Block</button>')+
'<button class="gray" data-act="use" data-uid="'+esc(u.uid)+'">Jaldi kaam mein kholo</button></div>';}).join("")||'<div class="muted">Koi user nahi</div>';}
$("search").oninput=drawU;$("filter").onchange=drawU;$("refU").onclick=loadU;
$("users").onclick=function(e){var a=e.target.getAttribute("data-act"),id=e.target.getAttribute("data-uid");if(!a)return;
if(a=="block"){var r=prompt("Block ki wajah (optional)","");if(r!==null)block(id,r);}
if(a=="unblock")unblock(id);
if(a=="coins"){var inp=document.querySelector('[data-in="'+id+'"]');sendCoins(id,inp.value);}
if(a=="use"){$("qUid").value=id;$("qUid").oninput();document.querySelector('[data-tab="quick"]').click();}};

async function loadR(){REPORTS=await api("reports");$("sReports").textContent=REPORTS.length;
$("reports").innerHTML=REPORTS.map(function(r){return '<div class="item"><b>'+esc(r.against_name||"")+'</b> <span class="muted">(ID '+esc(r.against)+')</span> ke khilaf<br>'+
esc(r.from_name||"")+' (ID '+esc(r.from)+'): <b>'+esc(r.reason)+'</b><div class="muted">'+ago(r.time)+'</div>'+
'<button class="red" data-act="rblock" data-uid="'+esc(r.against)+'" data-key="'+esc(r.key)+'">Block karo</button><button class="gray" data-act="rdone" data-key="'+esc(r.key)+'">Theek hai, hatao</button></div>';}).join("")||"Koi complaint nahi";}
$("reports").onclick=async function(e){var a=e.target.getAttribute("data-act"),k=e.target.getAttribute("data-key");if(!a)return;
if(a=="rblock")await block(e.target.getAttribute("data-uid"),"Complaint");await api("report_done",{key:k});loadR();};

async function loadL(){var L=await api("log");$("log").innerHTML=L.map(function(x){return '<div class="item"><b style="color:'+(x.coins>0?'#12a16b':'#e5484d')+'">'+(x.coins>0?"+":"")+fmt(x.coins)+'</b> ID '+esc(x.uid)+' '+esc(x.name||"")+' <span class="muted">'+new Date(x.time).toLocaleString()+'</span></div>';}).join("")||"Abhi koi coins nahi bheje";}

setInterval(function(){if(P){loadU();loadR();}},15000);
</script></body></html>
`;
