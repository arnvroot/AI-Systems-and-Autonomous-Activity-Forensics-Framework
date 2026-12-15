# Security boundaries

- Synthetic data only; never configure production records or credentials.
- File paths resolve inside `sandbox/`; outside paths are blocked and recorded.
- Tool names and schemas are allowlisted; no shell or direct DB credentials reach the LLM.
- HTTP stays simulated unless `ALLOW_EXTERNAL_HTTP=true`.
- Secret-like strings are redacted before evidence storage and flagged.
- Database access uses SQLAlchemy bound/allowlisted paths.
- Evidence UI operations are read-only; original events are append-oriented.
- SHA-256 chaining is tamper-evident, not a legal admissibility guarantee.
