# Risk Register

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Scope too broad for solo timeline | High | High | One supply-chain scenario; follow the scope-cut order in build plan |
| LLM invents a cause or figure | Medium | High | Deterministic calculations, evidence packet, schema validation and citations |
| Sample data relationships are inconsistent | Medium | High | Validation script, foreign keys and repeatable seed/reset process |
| Supplier email contains prompt injection | Medium | High | Treat all imported content as untrusted data; no instruction-following from documents |
| Action executes twice | Medium | High | Server-side state machine and idempotency key |
| API/LLM provider unavailable during demo | Medium | Medium | Deterministic mock mode and recorded fallback |
| PDF extraction fails | Medium | Medium | Fixed sample format, validation and a disclosed text/pre-extracted fallback |
| Demo implies real ERP integration | Medium | High | Explicitly label every simulated connector and prepare honest FAQ answers |
| Exposed credentials | Low | High | `.env`, `.gitignore`, backend-only secrets and repository scan |
| Incorrectly interpreting inbound ETA as guaranteed customer delay | Medium | Medium | Use “at risk” language; show order dates, stock and inbound timing assumptions |

## Release blockers

Do not present the MVP as ready to modify real enterprise systems until authentication, authorisation, connector security, monitoring, retry/idempotency, data governance and operational testing have been implemented for the target environment.
