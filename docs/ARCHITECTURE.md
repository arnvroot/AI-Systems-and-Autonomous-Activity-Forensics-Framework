# Architecture

Next.js investigator console -> FastAPI -> session/evidence services and controlled tool gateway -> PostgreSQL. Ollama is optional and reached only through its local HTTP API. Simulator mode exercises identical tool/evidence paths without model availability. SQLAlchemy supports PostgreSQL and a SQLite developer fallback.

Each event is redacted, assigned a session sequence number and linked to the previous SHA-256 hash. The canonical hash covers all evidence fields and predecessor hash. Detection adds findings and session risk; timeline endpoints order events by UTC timestamp and sequence. Exports include event hashes and a manifest hash. Isolation Forest uses one shared ten-feature schema for dataset trajectories and live sessions. It loads a versioned dataset-trained artifact when available, otherwise trains on prior sessions when there are enough, then uses a deterministic small-cohort fallback.
