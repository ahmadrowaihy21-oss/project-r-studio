# PROJECT R STUDIO — Public website

Arabic/English services and service-request page. Publish directory: `public`. Netlify Functions handle request validation and transactional email through Resend.

This is a strict allowlist export of the customer page from Sites version54, source commit a84ad90d9ba024f7078db592cdaccac3fa701dd8. Internal workspace, login, administrative APIs and credentials are excluded.

## Deployment
1. Set `RESEND_API_KEY` as a secret Netlify environment variable with Functions scope. Use a sending-only key restricted to the verified `sportixpartners.com` domain.
2. Deploy this repository with `npm run build`, publish directory `public`, and functions directory `netlify/functions` (configured in `netlify.toml`).
3. Verify `/api/contact-config` returns `{"enabled":true}`. Without the key, submission stays closed.
4. Submit one clearly labeled synthetic inquiry and verify both emails in Resend delivery logs and the destination inbox.

`POST /api/service-request` validates the service, UUID, name, phone, email, brief, consent, honeypot, origin, and request size. Native Netlify rate limiting allows five requests per IP/domain every 180 seconds. The server sends all request details to `ahmad.rowaihy@gmail.com` from `PROJECT R STUDIO <projectr@sportixpartners.com>`, with the customer's address as Reply-To. It then sends a fixed confirmation to the customer, with the administrator as Reply-To.

The browser keeps the same request UUID for unchanged retries. Separate Resend idempotency keys prevent duplicate administrator and customer emails for 24 hours. Success requires provider acceptance of the administrator email. A failed customer confirmation does not turn an accepted request into a failed submission; `confirmationSent` controls whether the UI mentions that email. Provider acceptance does not itself establish inbox delivery. The UUID is a request reference validated and echoed by the server, not a database receipt. Requests are delivered by email; no new request database, Netlify Forms storage, private founder dashboard sync, or Notion integration is added.

Run `npm test` for validation, escaping, stable retry payloads, provider failure, partial success, and missing-key behavior. Run `npm run build` for syntax checks. Keep secrets outside the repository and the publish directory.

No team workspace files or entry link are included. This does not constitute an audit of permissions on the separately hosted internal workspace.
