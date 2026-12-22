# GroundCheck AI — Frontend Demo Test Cases

These are manual UI tests for the static website. The demo reads precomputed results from `demo-data.json`; it does not call FastAPI, Groq, or ChromaDB.

## 1. Start the website locally

1. Extract the project folder.
2. Open a terminal in the folder containing `index.html`.
3. Run:

   ```bash
   python -m http.server 8000
   ```

4. Open `http://localhost:8000` in your browser.

Do not double-click `index.html`: the browser may block JavaScript `fetch()` from loading the JSON file when using the `file://` protocol.

## 2. Test scenarios

| Test | Scenario | Expected claim result | Expected fact result |
|---|---|---|---|
| TC-01 | Supported claim | 1 SUPPORTED | 1 PRESENT |
| TC-02 | Unsupported claim | 1 SUPPORTED, 1 UNSUPPORTED | No required facts |
| TC-03 | Missing qualification | 1 PARTIALLY_SUPPORTED | 1 MISSING |
| TC-04 | Contradicted claim | 1 CONTRADICTED | No required facts |

### TC-01 — Supported
- Select **Test 1 — Supported claim**.
- Click **Run verification**.
- Expected: total claims 1; supported 1; partial/contradicted 0; unsupported 0.
- Confirm evidence is displayed with the source filename, page number, and chunk ID.

### TC-02 — Unsupported
- Select **Test 2 — Unsupported claim**.
- Click **Run verification**.
- Expected: total claims 2; supported 1; unsupported 1.
- The free company laptop claim should show no validated evidence quotation.

### TC-03 — Missing qualification
- Select **Test 3 — Missing qualification**.
- Click **Run verification**.
- Expected: claim verdict PARTIALLY_SUPPORTED and required fact status MISSING.
- Confirm the result explains that the eligible full-time employee condition was omitted.

### TC-04 — Contradicted
- Select **Test 4 — Contradicted claim**.
- Click **Run verification**.
- Expected: claim verdict CONTRADICTED.
- Confirm the evidence says 18 days while the answer says 10 days.

## 3. Basic UI checks

- Change the scenario selector; the answer text should update.
- Edit the answer text; the word counter should update.
- Click the verify button; the report should refresh.
- Resize the browser to mobile width; the layout should stack into one column.
- Refresh the page; the first scenario should load again.

## 4. Important limitation

The current implementation is a **frontend portfolio demo** with static, precomputed scenario results. Editing the answer changes the text shown, but it does not run new claim extraction or AI verification. For real verification, connect the frontend to the deployed FastAPI `/documents/verify` endpoint and provide the document ID.
