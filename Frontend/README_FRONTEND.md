# GroundCheck AI — Static Frontend Demo

A recruiter-facing interactive frontend for the GroundCheck AI project.

## Files

- `index.html` — page structure and UI
- `style.css` — responsive dark dashboard styling
- `script.js` — scenario loading, rendering, and interactions
- `demo-data.json` — sample document metadata and precomputed test results
- `TEST_CASES.md` — local run instructions and expected test results

## Run locally

From this directory, run:

```bash
python -m http.server 8000
```

Then open `http://localhost:8000`.

Use a local server rather than opening `index.html` directly, because the browser needs to fetch `demo-data.json`.

## GitHub Pages

1. Add these files to the root of the public `GroundcheckerAI` repository.
2. Commit and push them to the `main` branch.
3. In GitHub, open **Settings → Pages**.
4. Under **Build and deployment**, select **Deploy from a branch**.
5. Select branch `main` and folder `/ (root)`, then save.
6. Wait for GitHub Pages to publish the site. The public URL will be shown in the Pages settings.

The URL typically looks like:

`https://aryan-ghasoliya.github.io/GroundcheckerAI/`

## Important

This is a static frontend demonstration. The sample scenarios are loaded from `demo-data.json`. It does not call the FastAPI backend, Groq, or ChromaDB, and it does not process uploaded PDFs. Do not enter API keys or secrets into these frontend files. A real end-to-end application needs a separately deployed backend and an API integration.
