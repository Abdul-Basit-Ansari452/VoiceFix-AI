# VoiceFix AI

Local food delivery voice reliability demo. Compare a shared transcription and structured extraction against a bounded second pass. Every write produces a simulation only. No real payment, delivery, refund or human transfer occurs.

## Quick start for the prepared workspace

Run `node start.mjs` in the project root after installing dependencies and building once. It starts both local services. Visit [Voice Playground](http://localhost:3000). Stop the launcher with Ctrl+C before restarting or rebuilding. Set OPENAI_API_KEY only in backend/.env and restart the launcher for live processing. Never paste the key into an evaluation label.

For a fresh checkout, use the setup below. Once installed, run `npm.cmd run build` inside frontend before using the combined launcher.

## Run locally

Use Python 3.12 with uv, Node 22 and npm. From the repository root in PowerShell, open two terminals.

### Backend

```powershell
Set-Location backend
uv sync --locked --python 3.12
if (!(Test-Path .env)) { Copy-Item .env.example .env }
uv run uvicorn voicefix.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

For live use, set OPENAI_API_KEY in backend/.env before starting or restart after editing. Never put the key in frontend configuration. Without a key the UI, SQLite context, and evaluation history remain available. Processing returns a safe error. There is no runtime fake mode or model fallback.

Startup creates and seeds backend/voicefix.db from [fictional records](data/fixture.json). The local [API reference](http://127.0.0.1:8000/docs) documents requests. Use a single backend worker. Proposals, the last three turns and correction state live in process memory until restart. Requests that change session state are serialized for the local demonstration.

### Frontend

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev
```

Open [Voice Playground](http://localhost:3000) in Chrome or Edge. Use localhost for microphone access and to match FRONTEND_ORIGIN. NEXT_PUBLIC_API_URL defaults to http://127.0.0.1:8000. For a local production build run `npm.cmd run build` then `npm.cmd start` instead of the dev server.

## Demonstration and live smoke test

Use only your own authorized demo speech with fictional details. Live comparisons send audio and scoped data to OpenAI and may incur charges. Browser recording requires WebM support. WAV, MP3 and WebM uploads are limited to 10 MiB by default. The server checks file type, container signatures and size before inference. Final audio decoding is provider-side. Temporary uploads are closed on read. Browser preview is local and removed on discard or leaving the screen.

1. Check Overview for API and model configuration. A configured key alone does not establish model access.
2. Select Ayesha Khan and examine her three orders in Context Explorer. The demo selector is a scope control without authentication. Use only on a trusted local machine.
3. Select an Evaluation script for the current customer from [the 22 prepared cases](data/evaluation_cases.json), or enter a custom expected transaction before comparison. Prepared labels stay client-side during inference and are locked for that run.
4. Record “Track QB-1005” or “QB-1050 ka status batao”. Preview and compare. Check both transcripts, decision, calls and timing. Clear input should use one transcription and one primary extraction. Inspect structured JSON for usage.
5. Record “Track QB-1006” to exercise ambiguity. Check that an unknown number never becomes an automatically selected nearby ID. Inspect the alternative transcript and secondary model call. State the complete correction “Track QB-1005” in the correction field.
6. Try “Cancel the second order, not the first”. Check the exact target and exclusions before using Confirm simulation. Confirming consumes both proposals. A correction invalidates older proposals. Use New session to start over. Modification items represent the desired replacement items. Refund confirmation only simulates a request for review.
7. Open Evaluation Analytics and score the original run before submitting another recording. Clarification turns and confirmations never replace the original result. Use the same independent label for both pipelines. Failed runs can also be labeled. For free speech without a preset label, supply an independently prepared label in Analytics. Score the current run before starting a new session.

## Interpretation

- The initial context includes the selected customer's ordered history, the small food menu, policies and current conversation. The full customer directory is excluded from model input. Both pipelines share this context, original transcription, primary extraction and validator.
- The enhanced path can add one contextual retranscription of the original bytes and one secondary extraction. It compares critical fields, preserves conflicting evidence and asks for clarification when needed. SDK retries are off. The default timeout is 30 seconds per provider request. A session allows 30 comparisons or corrections.
- Exact match compares intent, ID, ordered items with quantity, size and modifications, and ordered exclusions. Accuracy and correct actionable/read proposal rate coincide because only exact read or confirmation-ready proposals qualify. Incorrect proposals, clarifications, handoffs and errors remain in the denominator. The failed bucket includes handoffs. Even appropriate safety refusals count as unresolved.
- Timing starts at shared inference and includes validation through each decision. Upload, database storage, correction and confirmation are outside that interval. Standalone call counts and estimates include shared work on each side. Do not add the two estimates as a bill. Missing usage or pricing gives unknown. Cost configuration uses USD per audio minute and USD per million input, cached input and output tokens.
- SQLite stores structured comparison fields, timings, costs and evaluation labels. Raw audio, transcripts and evidence are excluded from these records. Evaluation history is global for the local evaluator. There is no production authentication, session expiry service or public deployment.
- Urdu and English recognition depend on the configured models. Deterministic checks cover numeric references, common English ordinals and selected negation patterns. Unverified references, including IDs spelled as words, may require clarification. Model agreement cannot establish correctness.

## Offline verification

```powershell
Set-Location backend
uv run pytest -q
Set-Location ../frontend
npm.cmd run lint
npm.cmd run typecheck
npm.cmd run build
```

Tests isolate SQLite in memory, clear the API key and use deterministic providers or a mock HTTP transport. No live inference is part of pytest. See [verification notes](specs/verification.md). The scripted cases contain no recordings and no measured model outcomes. No accuracy or savings claim follows from the offline suite or a small demo sample.

## Official API references

[Speech recognition and contextual prompts](https://developers.openai.com/api/docs/guides/speech-to-text) and [structured responses](https://developers.openai.com/api/docs/guides/structured-outputs) describe the SDK patterns. Check rates and model support before a live demo against [GPT-Transcribe](https://developers.openai.com/api/docs/models/gpt-transcribe), [GPT-4o mini](https://developers.openai.com/api/docs/models/gpt-4o-mini) and [GPT-5 mini](https://developers.openai.com/api/docs/models/gpt-5-mini).
