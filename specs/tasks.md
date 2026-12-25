# VoiceFix AI — Implementation Tasks

See [verification results](verification.md) for the owner's execution authorization, completed offline checks and open live checks. The 22 cases are labeled scripts awaiting recording.

## Development Rules

- Read spec.md and plan.md before starting.
- Follow AGENTS.md.
- Complete one task at a time.
- Write tests before or alongside implementation.
- Mark tasks complete only after successful verification.
- Stop after each task for owner review.

## T01 — Project Setup

Estimated time: 25 minutes

- [x] Initialize project folder.
- [x] Initialize Git repository.
- [x] Set up Python 3.12 with uv.
- [x] Install backend dependencies.
- [x] Initialize FastAPI application.
- [x] Create health check endpoint.
- [x] Create environment configuration.
- [x] Create .env.example and .gitignore.
- [x] Initialize Next.js frontend.
- [x] Configure TypeScript and Tailwind CSS.
- [x] Create fictional fixture data.
- [x] Write and run health endpoint tests.

Acceptance Criteria:

- Backend starts successfully.
- Frontend starts successfully.
- Health endpoint returns HTTP 200.
- No credentials in source code.
- Tests pass.

## T02 — Database and Transaction Validation

Estimated time: 30 minutes

- [x] Configure SQLite and SQLAlchemy.
- [x] Create customer model.
- [x] Create product model.
- [x] Create order model.
- [x] Create order item model.
- [x] Seed fictional business records.
- [x] Implement customer-scoped queries.
- [x] Create Pydantic transaction schemas.
- [x] Implement deterministic field validation.
- [x] Write database and validation tests.

Acceptance Criteria:

- Mock records can be retrieved.
- Customers cannot access other customers' orders.
- Invalid products and quantities are rejected.
- Unknown order IDs are not guessed.
- All related tests pass.

## T03 — Standard Voice AI Pipeline

Estimated time: 40 minutes

- [x] Create audio upload endpoint.
- [x] Validate supported audio types and file size.
- [x] Implement OpenAI speech transcription adapter.
- [x] Integrate GPT-Transcribe.
- [x] Integrate GPT-4o-mini.
- [x] Implement structured intent extraction.
- [x] Provide relevant business and customer context.
- [x] Apply deterministic transaction validation.
- [x] Implement error handling.
- [x] Write tests using fake OpenAI providers.
- [ ] Run a live smoke test if API access is available.

Acceptance Criteria:

- Audio can be submitted and transcribed.
- LLM returns validated structured output.
- Baseline uses proper business context.
- Uncertain or invalid requests fail safely.

## T04 — Context Engineering and Adaptive Routing

Estimated time: 45 minutes

- [x] Implement customer context retrieval.
- [x] Implement business context retrieval.
- [x] Implement conversation session context.
- [x] Implement transaction state context.
- [x] Implement deterministic ambiguity detection.
- [x] Create adaptive routing engine.
- [x] Implement context-aware retranscription.
- [x] Integrate GPT-5-mini for secondary extraction.
- [x] Implement bounded processing limits.
- [x] Record routing reasons.
- [x] Write adaptive routing tests.

Acceptance Criteria:

- Clear requests skip additional inference.
- Ambiguous requests trigger additional processing.
- Context remains scoped to the customer.
- Processing cannot enter an unlimited retry loop.
- Secondary processing failures are handled safely.

## T05 — Transaction Comparison and Confirmation

Estimated time: 35 minutes

- [x] Compare initial and alternative transaction candidates.
- [x] Detect conflicting order IDs.
- [x] Detect conflicting products and quantities.
- [x] Detect conflicting modifications.
- [x] Preserve negation and explicit exclusions.
- [x] Generate targeted clarification questions.
- [x] Implement confirmation endpoint.
- [x] Invalidate old confirmation after corrections.
- [x] Return simulated transaction receipts only.
- [x] Write conflict resolution and confirmation tests.

Acceptance Criteria:

- Conflicting transactions cannot execute silently.
- Unresolved ambiguity triggers clarification or handoff.
- Explicit confirmation is required for write actions.
- Stale confirmations are rejected.
- No real transaction occurs.

## T06 — Frontend Dashboard

Estimated time: 55 minutes

- [x] Create professional Next.js interface.
- [x] Create fictional customer selector.
- [x] Display customer order context.
- [x] Implement microphone recording.
- [x] Implement audio upload.
- [x] Integrate comparison endpoint.
- [x] Display standard pipeline results.
- [x] Display VoiceFix pipeline results.
- [x] Display contextual processing and routing reasons.
- [x] Display latency and estimated cost.
- [x] Implement clarification interface.
- [x] Implement simulated confirmation interface.
- [x] Handle loading, errors, and empty states.
- [x] Run frontend lint and type check.

Acceptance Criteria:

- Customer can record or upload voice.
- Both pipelines receive the same recording.
- Results appear side by side.
- Clarification and confirmation are functional.
- No fabricated metrics are displayed.

## T07 — Evaluation Engine

Estimated time: 30 minutes

- [x] Create evaluation database records.
- [x] Define expected transaction label format.
- [x] Implement exact transaction match evaluation.
- [x] Calculate incorrect unclarified proposals.
- [x] Calculate clarification rate.
- [x] Calculate correct actionable/read proposal rate.
- [x] Track processing latency.
- [x] Estimate API cost using available usage information.
- [x] Track model call counts.
- [x] Display comparison dashboard.
- [x] Write evaluation tests.

Acceptance Criteria:

- Both pipelines use identical ground truth.
- Clarification is not counted as completed resolution.
- Actual latency and cost information is displayed.
- Missing usage information appears as unknown.
- Metrics are calculated from actual results.

## T08 — Final Testing and Hackathon Demo

Estimated time: 35 minutes

- [x] Run complete backend test suite.
- [x] Run frontend lint.
- [x] Run frontend type checking.
- [x] Run frontend production build.
- [ ] Verify live OpenAI model access.
- [ ] Prepare approximately 20–30 labeled voice test cases if possible. Scripts prepared, recordings pending.
- [x] Test clear and ambiguous voice requests. Offline providers only.
- [x] Test negative instructions and customer corrections.
- [x] Test incorrect order IDs.
- [ ] Compare standard and enhanced pipeline performance.
- [x] Record actual test counts and limitations.
- [x] Prepare README and demo workflow.

Acceptance Criteria:

- All required offline tests pass.
- Frontend builds successfully.
- Live processing is verified or explicitly reported as blocked.
- Comparison dashboard displays actual measurements.
- Application is ready for a local hackathon demonstration.

## Total Estimated Development Time

295 minutes — approximately 4 hours and 55 minutes.

## Definition of Done

A task is complete only when:

- Required implementation exists.
- Acceptance criteria are satisfied.
- Relevant tests pass.
- Actual results are reported.
- Known limitations are documented.
- Owner has reviewed the completed task.