# Voice Chat control server (Cloudflare, same account as AFFI)

1. Cloudflare -> Workers & Pages -> Create -> Worker -> name it `voicechat` -> Deploy.
2. Edit code -> delete everything -> paste all of `worker.js` -> Deploy.
3. Storage -> KV -> Create namespace `VC_KV`.
4. Worker `voicechat` -> Settings -> Bindings -> Add -> KV namespace:
   variable name `VC_KV`, namespace `VC_KV`.
5. Worker -> Settings -> Variables and Secrets -> Add -> Secret:
   name `ADMIN_PASS`, value = your admin password.
6. Open https://voicechat.hness028.workers.dev/admin

The app already talks to https://voicechat.hness028.workers.dev
(change `server` in admin.json if the address is different).
