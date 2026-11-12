# PROJECT R STUDIO — Public website

Arabic/English services and service-request page. Publish directory: `public`. No build command or dependencies.

This is a strict allowlist export of the customer page from Sites version54, source commit a84ad90d9ba024f7078db592cdaccac3fa701dd8. Internal workspace, login, administrative APIs and credentials are excluded.

## Deployment checklist
1. Create a dedicated private GitHub repository and upload this folder.
2. Connect that repository to a new Netlify project. Publish `public`.
3. Enable Netlify Forms detection and deploy. Verify that `service-request` is registered with every named field.
4. Change `public/contact-config.json` to `{"enabled":true}` and deploy.
5. Send one clearly synthetic test inquiry and confirm it appears in Netlify Forms before accepting real inquiries.

The source currently keeps submission disabled pending registration verification. A successful form POST generates a client reference; it is not a server-generated receipt. Network errors can leave delivery uncertain, and retries can duplicate submissions. No automatic retries are implemented.

Inquiries are stored by Netlify Forms, not in GitHub. Access is through authorized Netlify accounts. There is no automatic sync to the private founder dashboard, Notion, email or other integrations. Client-side validation improves usability; Netlify handles native form capture and spam filtering. No custom server-side validation or rate limits from the original D1 backend are included in this export.

No team workspace files or entry link are included. This does not constitute an audit of permissions on the separately hosted internal workspace.
