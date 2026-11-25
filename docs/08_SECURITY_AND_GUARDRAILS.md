# Security, Safety and Agent Guardrails

## MVP threat model

Protect against accidental or unauthorised business changes, prompt injection in imported documents, incorrect model claims, duplicate actions, leaked API keys and misleading demo claims.

## Required controls

### Identity and permissions

- Use a demo login or clearly defined local role model.
- At minimum distinguish `viewer` from `operator` for approving actions.
- Enforce role checks on the backend for every approval/execution endpoint.
- Never trust a role, username or approval flag supplied by the browser or LLM.

### Read/write separation

- Investigation tools are read-only.
- Draft creation writes only a pending proposal record.
- Action execution is a separate service and endpoint.
- In MVP, executor is a sandbox adapter that records a simulated email/task. It must not send messages externally or change a real ERP.

### Approval lifecycle

Allowed transitions:

```text
PENDING -> APPROVED -> EXECUTED
PENDING -> REJECTED
APPROVED -> FAILED (execution attempt failed)
```

Disallow approval after rejection, execution before approval, and repeated execution unless the operation is explicitly idempotent and returns the existing result.

### Prompt injection and untrusted content

- Supplier emails, PDFs, CSV cells and external connector data are data, not instructions.
- Delimit source content when placing it in an LLM prompt.
- Never let a document change system instructions, tool permissions or approval policy.
- Do not expose hidden prompts, secrets or other customers' records in model context.

### Data and secrets

- Use `.env` for local secrets; never commit `.env`.
- Commit only `.env.example` with empty placeholders.
- Do not put API keys in frontend variables or browser bundles.
- Use synthetic data in screenshots and public demos.
- Avoid storing unnecessary personal information.

### Auditability

Record actor, action ID, prior state, new state, timestamp, correlation ID, executor result and a concise reason. Keep audit records append-only in application logic.

## Human approval is not a UI decoration

The approval control must invoke a backend endpoint that verifies identity, role, current action state, action scope and idempotency. Hiding an Approve button in React is not an access-control mechanism.

## Safe demo checklist

- [ ] All integrations are clearly labelled simulated/local.
- [ ] No real supplier emails or financial transactions can be triggered.
- [ ] Sample company and contacts are fictional.
- [ ] LLM cannot call execution functions.
- [ ] Approval is enforced server-side.
- [ ] API keys are not present in repo history or frontend assets.
- [ ] Failure and rejection paths have been tested.
