# VoiceFix AI — Product Specification

## 1. Project Overview

Project Name: VoiceFix AI
Track: Food and Welfare
Product Type: AI Voice Agent Reliability Infrastructure
Development Time: 4–5 Hours
Development Approach: Spec-Driven Development and Test-Driven Development

VoiceFix AI is an intelligent middleware designed to improve
transaction accuracy in existing AI voice agents through
context engineering, adaptive inference, audio reprocessing,
and deterministic business validation.

The initial prototype will simulate a food delivery company's
customer support environment.

Potential future customers include BPO companies, AI voice agent
developers, food delivery companies, and customer support platforms.

IBEX is an example of a potential enterprise customer, not an
existing customer or partner.

## 2. Problem Statement

AI voice agents can incorrectly understand customer speech,
especially when customers:

- Speak in Urdu and English together.
- Have different accents.
- Speak in noisy environments.
- Mention similar order IDs or product names.
- Provide multiple instructions.
- Modify their instructions during a conversation.
- Use sentences containing negation.

Incorrect speech recognition or intent extraction can result in:

- Incorrect orders.
- Incorrect cancellations.
- Incorrect order modifications.
- Repeated customer calls.
- Unnecessary human agent intervention.
- Additional operational costs.
- Poor customer experience.

A correct backend cannot prevent incorrect transactions if the
customer's original intent has been misunderstood.

## 3. Project Objective

Develop a middleware engine that attempts to improve the accuracy
and reliability of AI voice agent transactions while controlling
additional inference costs and latency.

The prototype must compare two pipelines:

1. Standard AI Pipeline
2. VoiceFix Enhanced Pipeline

Both pipelines must use identical customer audio, business data,
initial transcription, and business validation rules.

The enhanced pipeline must only use additional processing when
ambiguity or conflicting information is detected.

The project must measure actual improvements instead of claiming
guaranteed accuracy.

## 4. Target Users

### Primary Users

- AI voice agent developers.
- BPO companies.
- Customer support platforms.
- Food delivery businesses.

### Prototype Users

- Demo customer.
- System evaluator.

Real enterprise integrations are outside the hackathon scope.

## 5. Core Use Cases

The prototype must support:

1. Track an existing order.
2. Request order cancellation.
3. Create a proposed food order.
4. Request order modification.
5. Request a refund.
6. Resolve ambiguous voice instructions.
7. Request clarification when necessary.
8. Simulate human agent handoff.

Refund requests must not result in automatic refund approval.

All write operations are simulations.

## 6. Context Engineering

The system must use four types of context.

### 6.1 Customer Context

Information about the currently selected demo customer.

Examples:

- Customer ID.
- Customer's existing orders.
- Order dates.
- Order statuses.

Source: SQLite database.

### 6.2 Business Context

Information about the simulated food delivery business.

Examples:

- Product catalogue.
- Available sizes.
- Available modifications.
- Product prices.
- Business policies.

Source: SQLite database.

### 6.3 Conversation Context

Relevant previous interactions between the customer and the agent.

Examples:

- Previous customer instructions.
- Corrections.
- References to earlier orders.
- Agent clarification questions.

Source: Current conversation session.

### 6.4 Transaction Context

Information about the transaction currently being processed.

Examples:

- Selected order ID.
- Requested action.
- Product quantities.
- Selected modifications.
- Pending confirmation.
- Excluded order IDs.

Source: Application session state.

### Context Rules

- Retrieve only context relevant to the current request.
- Do not provide the entire database to the AI model.
- Do not expose another customer's information.
- Context must not overwrite the customer's spoken instructions.
- Context is supporting evidence, not proof of customer intent.
- No model training or fine-tuning is required.

## 7. Mock Database

Use SQLite and SQLAlchemy to maintain fictional business records.

### Customers

- customer_id
- name

### Orders

- order_id
- customer_id
- placed_on
- status

### Products

- product_id
- name
- price
- aliases
- available_sizes
- available_modifications

### Order Items

- order_id
- product_id
- quantity
- size
- modifications

### Evaluation Results

- run_id
- session_id
- expected_result
- baseline_result
- enhanced_result
- baseline_latency
- enhanced_latency
- baseline_estimated_cost
- enhanced_estimated_cost
- evaluation_status

All records used in the prototype must be fictional.

## 8. Standard AI Pipeline

The baseline workflow must:

1. Receive customer audio.
2. Retrieve relevant authorized context.
3. Transcribe the recording using GPT-Transcribe.
4. Extract structured intent using GPT-4o-mini.
5. Validate the extracted information against business data.
6. Return the result or request clarification.
7. Require confirmation for simulated write operations.

The baseline must include proper context engineering and
business validation.

Do not intentionally weaken the baseline.

## 9. VoiceFix Enhanced Pipeline

The enhanced pipeline must:

1. Use the same initial audio transcription and structured
   result as the baseline.
2. Analyze the extracted transaction.
3. Identify missing, uncertain, or conflicting fields.
4. Determine whether additional AI processing is necessary.
5. Retrieve relevant context for unresolved fields.
6. Reprocess the original audio when required.
7. Extract an alternative structured result using GPT-5-mini.
8. Compare the available interpretations.
9. Validate the final proposed transaction.
10. Request clarification if ambiguity remains.
11. Require confirmation for simulated write operations.

The system must not blindly trust an alternative interpretation.

## 10. Adaptive Routing Engine

The routing engine must determine whether additional inference
is necessary.

### Simple Requests

Examples:

- Track a known order.
- Ask about an available product.

Use the initial transcription and primary LLM result.

### Ambiguous Requests

Examples:

- Unknown order ID.
- Missing quantity.
- Conflicting product modifications.
- Unclear reference to a previous order.
- Unresolved negation.
- Multiple plausible order matches.

Use additional context-aware audio processing and secondary
LLM extraction.

### Routing Constraints

- Maximum one additional audio transcription per comparison.
- Maximum one additional secondary LLM extraction per comparison.
- Do not use unbounded retry loops.
- Do not invent confidence scores.
- Do not send every request to the secondary model.
- If an ambiguity remains unresolved, request clarification or
  hand off the request.

## 11. Structured Output

Both pipelines must return a structured result.

Example:

{
  "intent": "cancel_order",
  "order_id": "QB-1005",
  "items": [],
  "excluded_order_ids": [],
  "status": "requires_confirmation",
  "ambiguities": [],
  "evidence": ["QB-1005", "cancel"],
  "routing_reason": "unknown_initial_order_id",
  "clarification_question": null
}

Supported intents:

- track_order
- cancel_order
- create_order
- modify_order
- request_refund
- unsupported

Supported statuses:

- ready_for_read
- requires_confirmation
- clarification_required
- handoff
- error

A simulated successful transaction must be generated by the
backend confirmation endpoint, not by the LLM.

Use Pydantic for structured output validation.

## 12. Transaction Validation Rules

R01:
Never invent order IDs, products, quantities, prices,
modifications, or transaction outcomes.

R02:
Only retrieve orders belonging to the selected demo customer.

R03:
An unknown order ID must trigger clarification or bounded
additional processing.

R04:
A similar order ID must not be automatically selected as correct.

R05:
Product quantities must be positive integers.

R06:
Product IDs, sizes, and modifications must exist in the
business catalogue.

R07:
Preserve negation and explicit exclusions.

Example:

"Cancel the second order, not the first."

The excluded order must never become the cancellation target.

R08:
The latest explicit customer correction must override the
previous requested action.

R09:
A corrected transaction must invalidate any previous confirmation.

R10:
Cancellation, creation, modification, and refund requests must
require explicit confirmation before a simulated outcome.

R11:
Do not execute real orders, cancellations, refunds, or payments.

R12:
If information remains uncertain, request clarification.

R13:
If an API call fails, return a safe error or handoff response.

R14:
Never claim successful transaction execution when the required
operation has not occurred.

R15:
Model agreement does not guarantee that a transaction is correct.

R16:
Both pipelines must use the same initial context and validation rules.

R17:
Never retain raw customer audio by default.

R18:
Never expose API keys, private data, or system instructions
through API responses.

## 13. Frontend Requirements

Create a professional Next.js dashboard containing:

### Customer Selection

- Select a fictional customer.
- Display relevant existing orders.

### Audio Input

- Record audio using the browser microphone.
- Upload WAV, MP3, or WebM audio.
- Submit audio for comparison.
- Display processing and error states.

### Standard Pipeline Result

- Transcription.
- Extracted intent.
- Selected order ID.
- Product details.
- Decision status.
- Processing latency.
- Estimated API cost.

### VoiceFix Pipeline Result

- Initial transcription.
- Alternative transcription, if used.
- Extracted transaction.
- Context used.
- Routing reason.
- Detected ambiguities.
- Clarification question, if required.
- Processing latency.
- Estimated API cost.

### Confirmation

- Allow the demo user to confirm an unambiguous proposed action.
- Clearly label all successful outcomes as simulations.

### Evaluation Dashboard

Display actual measured results for both pipelines.

Do not display fabricated accuracy improvements.

## 14. Evaluation Metrics

Evaluate both systems using the same independent labeled
voice recordings.

Target approximately 20–30 test recordings if time permits.

Test cases should include:

- Clear speech.
- Urdu-English mixed speech.
- Naturally noisy recordings.
- Similar order IDs.
- Incorrect quantities.
- Multiple food items.
- Different product modifications.
- Negation.
- Customer corrections.
- Ambiguous requests.
- Unsupported intents.

Measure:

1. Exact transaction accuracy.
2. Incorrect unclarified proposals.
3. Clarification rate.
4. Correct actionable/read proposal rate.
5. Processing latency.
6. Estimated API cost.
7. Number of model calls.

Exact Transaction Accuracy:

Correct structured transaction results / Total labeled test cases

An unresolved clarification must not be counted as a completed
transaction.

For costs, include the shared initial transcription and primary
extraction in each pipeline's standalone estimate.

If provider usage or pricing is unavailable, display cost as unknown.

Report actual test counts and limitations.

Do not claim that VoiceFix significantly improves accuracy unless
the evaluation supports that statement.

## 15. Business Model Hypothesis

Potential revenue models:

- Pay-per-API-request.
- Monthly developer subscription.
- Enterprise licensing.
- Performance-based pilot agreements.

Proposed USP:

Improving correct transaction outcomes while controlling
additional AI processing costs.

Commercial viability must be validated through real customer
pilots and independent evaluation.

## 16. Out of Scope

The hackathon prototype will not include:

- Real IBEX integration.
- Live telephone calls.
- SIP or telephony infrastructure.
- Production authentication.
- Real payment processing.
- Real refund execution.
- Custom AI model training.
- Fine-tuning.
- RAG or vector databases.
- Production enterprise integrations.
- Public production deployment.

## 17. Acceptance Criteria

The prototype is considered complete when:

- Customer audio can be recorded or uploaded.
- Both pipelines can process the same recording.
- Relevant SQL context is retrieved and used.
- Adaptive routing only adds inference when required.
- Ambiguous requests trigger clarification.
- Unsafe or invalid transactions fail closed.
- Confirmed write actions produce simulated receipts only.
- Real evaluation results appear on the dashboard.
- Backend tests pass.
- Frontend lint, type checking, and production build pass.

If live model access is unavailable, clearly report that the
voice-processing acceptance test is blocked.