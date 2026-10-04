# Claude Code handoff: build the dashboard page

Build a polished, responsive, single-page presentation dashboard inside `site/`.

## Hard constraints

- The final site must be static and work on Cloudflare Pages without a Python server.
- `site/index.html` must be the entry point.
- Put any CSS and JavaScript under `site/assets/`.
- Do not add Streamlit, Dash, Flask, FastAPI, Node server code, a database, or server-side sessions.
- Do not place API keys, tokens, passwords, private URLs, or personal data in browser-delivered files.
- Do not change files under `docs/` unless deployment requirements genuinely change.
- Do not weaken or replace Cloudflare Access. Authentication is configured outside the repository.
- Keep the page usable at common laptop presentation sizes and on mobile.
- Provide a clear loading state and a readable error message if a data file cannot load.
- Avoid dependencies when practical. If a CDN dependency is used, pin an explicit version.

## Recommended implementation

- HTML/CSS/JavaScript for layout and interaction.
- Plotly.js for interactive charts, or Python-generated Plotly HTML if the data is prepared offline.
- Place sanitized browser-safe data in `data/public/` or copy deployable JSON/CSV into `site/data/`.
- Include filters only when they materially help the presentation.

## Deliverables

1. Finished `site/index.html`.
2. Any required files under `site/assets/` and `site/data/`.
3. A short `site/CONTENT_NOTES.md` describing where titles, annotations, and data should be updated.
4. Verify that opening `site/index.html` locally shows a useful page without a build server, unless browser CORS rules require a simple local static server for external data files.
5. Confirm that no private input data or credentials are included in the deployable `site/` directory.

## Content still needed from the owner

- Presentation topic and audience.
- Source data or a sanitized sample.
- Required KPIs and charts.
- Preferred language, color palette, logo, and presentation aspect ratio.

