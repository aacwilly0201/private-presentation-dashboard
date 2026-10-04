# Private Presentation Dashboard

This repository is the source for a single-page presentation dashboard hosted on Cloudflare Pages and protected by Cloudflare Access.

## Architecture

1. Source code is stored in a **private GitHub repository**.
2. Cloudflare Pages deploys the static contents of `site/` whenever `main` changes.
3. Cloudflare Access authenticates visitors before Cloudflare serves the site.
4. Only explicitly allowed email addresses or email domains may sign in.

## Repository layout

- `site/` — deployable static website. Cloudflare's output directory must be set to `site`.
- `data/public/` — optional sanitized data safe to send to every authorized browser.
- `data/private/` — ignored local source data. Never commit this directory.
- `docs/DEPLOYMENT.md` — complete GitHub, Cloudflare Pages, and Access setup.
- `docs/SECURITY.md` — security checklist and limitations.
- `CLAUDE_CODE_BRIEF.md` — handoff specification for building the dashboard page.

## Cloudflare Pages settings

- Production branch: `main`
- Framework preset: `None`
- Build command: `exit 0`
- Build output directory: `site`

## Important

This is a static dashboard. Any data embedded in HTML, JavaScript, JSON, or CSV is downloadable by an authorized visitor. Do not publish secrets, passwords, API keys, personal data, or unnecessary row-level records.
