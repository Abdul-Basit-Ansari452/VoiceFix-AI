# VoiceFix AI — Technical Implementation Plan

## 1. Technology Stack

### Backend

- Python 3.12
- FastAPI
- uv
- Uvicorn
- Pydantic v2
- Pydantic Settings
- SQLAlchemy
- SQLite
- OpenAI Python SDK
- Pytest
- HTTPX

### AI Models

Speech Recognition:
- gpt-transcribe

Primary LLM:
- gpt-4o-mini

Secondary LLM:
- gpt-5-mini

Use the configured models through the OpenAI API.
Actual model access must be verified.

### Frontend

- Next.js App Router
- TypeScript
- Tailwind CSS
- shadcn/ui (if needed)
- Browser MediaRecorder API
- Recharts (optional)

### Optional

- Pandas for evaluation analysis.

Do not use LangChain, LangGraph, embeddings, or vector databases
for the initial prototype unless explicitly approved.

## 2. Project Architecture

voicefix-ai/
├── AGENTS.md
├── README.md
├── specs/
│   ├── spec.md
│   ├── plan.md
│   └── tasks.md
├── backend/
│   ├── pyproject.toml
│   ├── .env.example
│   ├── voicefix/
│   │   ├── __init__.py
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── schemas.py
│   │   ├── db.py
│   │   ├── models.py
│   │   ├── providers.py
│   │   ├── context.py
│   │   ├── validator.py
│   │   ├── router.py
│   │   ├── pipeline.py
│   │   └── evaluation.py
│   └── tests/
├── frontend/
│   ├── app/
│   ├── components/
│   ├── lib/
│   └── package.json
└── data/
    ├── fixture.json
    └── evaluation_cases.json

## 3. Backend Component Responsibilities

### main.py

- Initialize FastAPI.
- Configure CORS.
- Register API endpoints.
- Handle API errors.
- Manage application lifecycle.

### config.py

- Load environment variables.
- Configure OpenAI models.
- Configure database connection.
- Define timeouts and processing limits.
- Keep API keys server-side.

### schemas.py

- Define Pydantic request and response models.
- Define transaction result schemas.
- Define evaluation schemas.
- Define confirmation and clarification schemas.

### db.py

- Initialize SQLite.
- Seed fictional business records.
- Manage customer-scoped data retrieval.
- Store comparison and evaluation results.

### models.py

Define SQLAlchemy database models:

- Customer
- Order
- Product
- OrderItem
- EvaluationResult

### providers.py

- Define speech transcription interface.
- Define LLM extraction interface.
- Implement OpenAI provider adapters.
- Collect provider usage information when available.
- Support deterministic fake providers for testing.

### context.py

Retrieve and assemble:

- Customer context.
- Business context.
- Relevant order context.
- Conversation context.
- Current transaction context.

Only retrieve information required for the current request.

### validator.py

Implement deterministic checks for:

- Order ownership.
- Valid order IDs.
- Valid products and modifications.
- Required information.
- Positive quantities.
- Excluded order IDs.
- Business constraints.
- Confirmation requirements.

### router.py

Implement adaptive routing decisions.

Return:

- Whether extra inference is required.
- Reason for routing.
- Relevant unresolved fields.
- Processing budget limits.

### pipeline.py

Orchestrate:

1. Shared initial transcription.
2. Shared primary intent extraction.
3. Baseline result.
4. Enhanced routing decision.
5. Context-aware retranscription when necessary.
6. Secondary LLM extraction.
7. Transaction candidate comparison.
8. Business validation.
9. Clarification or confirmation decision.

### evaluation.py

- Compare outputs against independent ground truth.
- Calculate exact transaction accuracy.
- Calculate clarification and actionable proposal rates.
- Measure latency.
- Estimate cost from actual usage and configured documented rates.
- Track model-call counts.
- Return aggregate comparison metrics.

## 4. Adaptive Inference Workflow

Customer Audio
    |
Retrieve Relevant Context
    |
GPT-Transcribe
    |
GPT-4o-mini Structured Extraction
    |
Transaction Validation
    |
    +--> Standard Pipeline Result
    |
Adaptive Routing Decision
    |
    +--> Clear Request --> Enhanced Result Without Extra Calls
    |
    +--> Ambiguous Request
            |
       Context-Aware Audio Reprocessing
            |
       GPT-5-mini Structured Extraction
            |
       Compare Transaction Candidates
            |
       Deterministic Validation
            |
       Clarification or Confirmation
            |
       Enhanced Pipeline Result

Initial transcription and primary extraction must be shared.

Do not use separate weak and strong prompts to manipulate the
baseline comparison.

## 5. API Endpoints

### GET /health

Check backend service availability.

Do not expose environment variables or credentials.

### GET /api/demo/context

Retrieve fictional customer information and scoped orders.

### POST /api/compare

Request:

- Audio file.
- Demo customer ID.
- Optional session ID.

Response:

- Run ID.
- Initial transcription.
- Standard pipeline result.
- VoiceFix pipeline result.
- Processing latency.
- Estimated API cost.
- Model call counts.
- Routing reasons.
- Clarification or pending-confirmation information.

### POST /api/clarify

Request:

- Run ID.
- Session ID.
- Customer clarification.

Update the active transaction proposal and invalidate old
confirmation tokens.

### POST /api/confirm

Request:

- Proposal ID.
- Session ID.
- Explicit confirmation.

Return only a simulated receipt for the authorized current
transaction.

Reject stale or mismatched proposals.

### POST /api/evaluations

Store independently entered expected transaction results and
calculate each pipeline's correctness.

### GET /api/evaluations/summary

Return actual aggregate comparison metrics.

## 6. Environment Configuration

OPENAI_API_KEY=
DATABASE_URL=sqlite:///./voicefix.db
TRANSCRIPTION_MODEL=gpt-transcribe
PRIMARY_MODEL=gpt-4o-mini
SECONDARY_MODEL=gpt-5-mini
PROVIDER_TIMEOUT_SECONDS=30
MAX_AUDIO_BYTES=10485760
MAX_COMPARISONS_PER_SESSION=30
FRONTEND_ORIGIN=http://localhost:3000

Keep real credentials out of Git.

## 7. Testing Strategy

Use test-driven development.

### Unit Tests

- Customer context retrieval.
- Order validation.
- Product validation.
- Quantity validation.
- Negation and exclusions.
- Routing decisions.
- Transaction comparison.
- Confirmation and clarification.
- Evaluation metrics.

### Integration Tests

- Health endpoint.
- Context endpoint.
- Audio upload validation.
- Comparison endpoint with mock AI providers.
- Confirmation endpoint.
- Evaluation endpoint.

### Live Smoke Test

- Use one authorized voice recording.
- Verify configured OpenAI model access.
- Check actual transcription and structured extraction.
- Record usage and latency when available.

Do not require OpenAI API access for offline unit tests.

## 8. Implementation Timeline

Phase 1:
Project setup and database foundation.

Phase 2:
Speech recognition and standard AI pipeline.

Phase 3:
Context engineering and adaptive routing.

Phase 4:
Transaction comparison and validation.

Phase 5:
Frontend dashboard.

Phase 6:
Evaluation and hackathon preparation.

Total development target: 4–5 hours.

## 9. Deployment

Initial target:

- Local FastAPI backend.
- Local Next.js frontend.
- Local SQLite database.

Potential future deployment:

- Vercel frontend.
- Cloud-hosted FastAPI backend.
- PostgreSQL database.

Public deployment is outside the initial scope.