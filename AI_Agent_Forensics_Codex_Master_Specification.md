# AI-AGENT FORENSICS

Evidence-Grounded Forensic Investigation of Local AI-Agent Activities

CODEx-READY MASTER PROJECT BUILD SPECIFICATION

Updated architecture: Ollama + Local Tool-Calling LLM + NVIDIA Nemotron-Agentic-v1 + Controlled Forensic Scenarios


| Item | Selected Technology |

| --- | --- |

| Project type | Web-based AI-agent activity monitoring and digital-forensics platform |

| Local AI runtime | Ollama |

| Local model | Tool-capable Qwen family model; configurable through environment variable |

| Public dataset | NVIDIA Nemotron-Agentic-v1 - interactive_agent subset |

| Backend | Python + FastAPI |

| Database | PostgreSQL |

| Frontend | Next.js + TypeScript + Tailwind CSS |

| Detection | Rules + Isolation Forest + configurable risk scoring |

| Integrity | SHA-256 chained evidence events |

| Deployment | Docker Compose where practical; local Ollama service |

Purpose: This file is the source of truth for Codex. Place it in the project root and instruct Codex to build the system incrementally, run tests, fix errors, and keep the application runnable after every milestone.


## 1. Executive Summary

AI agents can perform multi-step work using files, databases, APIs, code execution and other tools. A final chat response alone does not show what the agent actually did. This project builds a forensic observability layer around a locally running AI agent so investigators can reconstruct the complete action chain.

The upgraded implementation uses Ollama as the local model runtime. A tool-capable local model is wrapped by an agent controller that exposes only controlled project tools. Every prompt, model decision, tool request, target access, result, error and security-relevant action is converted into a normalized forensic event before being stored.

The project also uses the NVIDIA Nemotron-Agentic-v1 public dataset as an external source of realistic agent/tool-use trajectories. The interactive_agent subset is the preferred source. It is not treated as a ready-made cyberattack dataset; instead it supplies realistic agentic behavior for import, feature engineering, evaluation and baseline/anomaly experiments. Controlled project scenarios generate known normal, significant, suspicious, blocked and failed cases.


## 2. Problem Statement

Modern AI agents can autonomously decide which tools to call and what resources to access. This creates a forensic visibility problem: after an incident, an investigator needs to know what the user requested, what the model decided, which tool was invoked, what resource was touched, whether data left the controlled environment, and whether the recorded evidence was modified.

The platform captures AI-agent activities as structured forensic evidence, detects suspicious patterns, assigns risk/anomaly scores, reconstructs a chronological timeline, verifies evidence integrity, and produces investigator-friendly exports and reports.


## 3. Project Objectives

- Run a real local AI agent through Ollama without requiring a cloud LLM API for the core demonstration.

- Instrument all controlled agent actions rather than relying on the final natural-language response.

- Use a recognized public agentic dataset for realistic tool-use trajectories and reproducible experiments.

- Generate controlled forensic scenarios with known security outcomes.

- Detect suspicious behavior using explainable rules and Isolation Forest anomaly scoring.

- Preserve evidence integrity using SHA-256 event hash chaining.

- Provide an investigator dashboard, timeline, filters, findings, raw evidence view and report/export functions.


## 4. Scope and Safety Boundaries

- All demonstrations must run in an authorized local/project environment.

- Use synthetic employee records, fake credentials and test resources only.

- Do not expose production credentials, private employee data or unrestricted host-system resources.

- The Ollama agent may access only tools explicitly registered by the project controller.

- Code execution must be simulated or sandboxed; never provide unrestricted shell execution to the model.

- External HTTP access should default to an allowlist or simulation mode for reproducible demos.

- Original evidence records are append-oriented from the application UI.

- All stored timestamps use UTC; UI may convert them for display.


## 5. Final System Architecture

    User / Investigator

    |

    v

    Next.js Investigator UI

    |

    v

    FastAPI Backend / Agent Controller

    |

    +----> Ollama Local API ----> Tool-capable Local LLM

    |                               |

    |                               v

    |                         Tool-call decision

    |                               |

    v                               v

    Forensic Instrumentation <---- Controlled Tool Gateway

    |                    | file_reader / file_writer

    |                    | database_query

    |                    | http_client

    |                    | code_executor (simulated/sandboxed)

    |                    | data_exporter

    v

    Evidence Logger + Redaction + SHA-256 Hash Chain

    |

    v

    PostgreSQL

    |

    +----> Rule Detection

    +----> Isolation Forest / Statistical Baseline

    +----> Timeline / Correlation Engine

    |

    v

    Findings + Risk Classification + Reports / JSON / CSV / PDF

Dataset path: NVIDIA Nemotron-Agentic-v1 -> dataset importer -> normalized trajectory/events or session-level behavioral features -> analysis/evaluation pipeline. Controlled simulator/Ollama runs remain the source of demonstrable labeled forensic incidents.


## 6. Technology Stack


| Layer | Technology | Purpose |

| --- | --- | --- |

| Frontend | Next.js + TypeScript | Dashboard, sessions, timeline, findings, evidence, reports, agent console |

| UI | Tailwind CSS + chart library | Responsive investigator interface and analytics |

| Backend | Python + FastAPI | REST API, orchestration, agent controller, validation |

| Local AI | Ollama | Local model serving and tool/function calling |

| Model | Qwen tool-capable model (configurable) | Local reasoning and controlled tool selection |

| Database | PostgreSQL | Sessions, events, findings, artifacts, reports, dataset imports |

| ORM | SQLAlchemy | Models, migrations and queries |

| Validation | Pydantic | Request/response and tool schemas |

| ML | scikit-learn IsolationForest | Unsupervised anomaly scoring |

| Dataset | NVIDIA Nemotron-Agentic-v1 | Public agent/tool-use trajectories |

| Reports | ReportLab | PDF investigation reports |

| Testing | Pytest + Playwright | Backend, scenario and UI tests |

| Deployment | Docker Compose + local Ollama | Repeatable local development |


## 7. Public Dataset Specification


### 7.1 Primary dataset

Use NVIDIA Nemotron-Agentic-v1, with the interactive_agent subset as the primary external dataset. The official dataset is distributed as text + metadata in JSONL form and contains multi-turn trajectories involving a user, an agent and a tool execution environment. The project should preserve dataset attribution and license information in docs/DATASET.md.


### 7.2 Why this dataset fits

- Contains multi-turn agent trajectories rather than ordinary static text.

- Contains tool definitions and tool-call behavior that can be mapped to forensic events.

- Provides realistic baseline agentic behavior for feature engineering and evaluation.

- Complements, but does not replace, controlled security scenarios because the public dataset is not a labeled forensic attack corpus.


### 7.3 Dataset fields to preserve


| Source field | Project use |

| --- | --- |

| uuid | Source trajectory identifier / provenance |

| messages | Extract user, assistant and tool interaction sequence |

| tools | Available tool definitions and tool names |

| reasoning | Optional metadata; do not expose hidden/private reasoning in UI |

| license | Dataset provenance |

| used_in | Source metadata/provenance |


### 7.4 Dataset ingestion policy

1. Download/cache only the required subset for development; do not require the full dataset for normal application startup.

1. Create scripts/download_dataset.py and scripts/prepare_dataset.py.

1. Allow --limit for a project-sized sample such as 1,000-5,000 trajectories.

1. Keep raw downloaded data outside Git using data/raw/ and .gitignore.

1. Write normalized outputs to data/processed/ as JSONL or Parquet.

1. Record source UUID, subset, import time and transformation version.

1. Never relabel public trajectories as attacks without an explicit project rule/experiment.


### 7.5 Dataset-derived ML features


| Feature | Meaning |

| --- | --- |

| event_count | Total normalized events in a session/trajectory |

| tool_call_count | Number of tool calls |

| tool_diversity | Count of unique tools |

| failed_action_count | Failed/invalid actions where observable |

| external_call_count | HTTP/API-like tool activity |

| sensitive_access_count | Project-controlled sensitive target matches |

| data_volume | Bytes/records where known or simulated |

| action_rate | Events per time window for live/simulated sessions |

| sequence_complexity | Tool transitions / action-chain complexity |

| unusual_time_gap | Timing irregularity for live/simulated sessions |


## 8. Ollama Integration Specification


### 8.1 Role of Ollama

Ollama is the local model runtime, not the dataset. The backend communicates with the Ollama service through its local API. The selected model must support reliable structured/tool calling. The model name must be configurable through OLLAMA_MODEL rather than hard-coded.


### 8.2 Required environment variables

    OLLAMA_BASE_URL=http://localhost:11434

    OLLAMA_MODEL=<tool-capable-qwen-model>

    DATABASE_URL=postgresql+psycopg://...

    APP_ENV=development

    ALLOW_EXTERNAL_HTTP=false

    DATASET_SAMPLE_LIMIT=5000


### 8.3 Agent-controller behavior

1. Receive the user prompt and create a session.

1. Log the prompt as evidence.

1. Send conversation + registered tool schemas to Ollama.

1. If the model requests a tool, validate the tool name and arguments against Pydantic schemas.

1. Create a pre-execution evidence event.

1. Apply authorization/policy checks.

1. Execute only the controlled project tool.

1. Log result, failure or block status.

1. Return the tool result to the model and continue until final response or safety/step limit.

1. Log final response and close/analyze the session.


### 8.4 Agent limits

- Maximum tool-call steps per run must be configurable.

- Tool arguments must be validated.

- Paths must be constrained to a sandbox directory.

- Database queries must target the demo database/allowlisted tables.

- HTTP must be simulated or allowlisted by default.

- Secrets must be redacted before persistence.


## 9. Functional Requirements


| ID | Requirement |

| --- | --- |

| FR-01 | Create an investigation/session for an AI-agent run. |

| FR-02 | Capture initial user prompt and session metadata. |

| FR-03 | Run a local Ollama-backed agent in controlled mode. |

| FR-04 | Capture model/tool/file/database/API/code/export events. |

| FR-05 | Record timestamp, actor, tool, target, action, status and metadata. |

| FR-06 | Calculate SHA-256 integrity hash for each evidence event. |

| FR-07 | Detect predefined suspicious patterns using explainable rules. |

| FR-08 | Calculate anomaly score from behavioral features. |

| FR-09 | Classify events/sessions as Normal, Significant or Suspicious. |

| FR-10 | Reconstruct chronological forensic timeline. |

| FR-11 | Search, filter and inspect events and relationships. |

| FR-12 | Show dashboard statistics and suspicious activity. |

| FR-13 | Export evidence as JSON/CSV. |

| FR-14 | Generate PDF investigation report. |

| FR-15 | Provide deterministic controlled scenarios. |

| FR-16 | Import a project-sized subset of NVIDIA Nemotron-Agentic-v1. |

| FR-17 | Preserve dataset provenance and transformation metadata. |

| FR-18 | Verify evidence hash chain and report first mismatch. |

| FR-19 | Allow simulator mode even if Ollama is unavailable. |

| FR-20 | Expose health status for API, database and Ollama dependencies. |


## 10. Event / Evidence Schema


| Field | Type | Meaning |

| --- | --- | --- |

| event_id | UUID | Immutable event identifier |

| session_id | UUID | Investigation/session identifier |

| timestamp_utc | datetime | Event time in UTC |

| sequence_no | integer | Order within session |

| actor | string | user / agent / tool / system / dataset |

| event_type | enum | prompt, action, file, db, api, code, export, response, error, policy |

| action | string | read, write, query, call, execute, upload, download, block, respond |

| target | string | Sanitized path/table/endpoint/resource |

| tool_name | string | Tool selected by agent |

| status | enum | success / failed / blocked / pending |

| risk_score | float | 0-100 project risk estimate |

| anomaly_score | float | Normalized anomaly contribution |

| classification | enum | normal / significant / suspicious |

| metadata_json | JSON | Non-sensitive structured context |

| parent_event_id | UUID nullable | Parent agent action |

| correlation_id | string nullable | Links related actions |

| source_type | enum | ollama / simulator / dataset |

| source_reference | string nullable | Dataset UUID or run provenance |

| previous_hash | string | Hash-chain predecessor |

| event_hash | string | Integrity hash |

| redaction_flags | JSON | Fields sanitized |


## 11. Database Design


| Table | Core fields / purpose |

| --- | --- |

| sessions | id, started_at, ended_at, prompt, agent_name, model_name, source_type, status, risk_score, anomaly_score, summary |

| events | Normalized forensic event schema above |

| findings | id, session_id, event_id, rule_id, severity, score, explanation, created_at |

| artifacts | id, event_id, artifact_type, name, path/hash, size, metadata |

| reports | id, session_id, generated_at, report_type, file_reference, integrity_hash |

| dataset_imports | id, dataset_name, subset, source, sample_count, imported_at, transform_version, license |

| ml_models | id, algorithm, trained_at, feature_schema, parameters, metrics, artifact_path |

| optional users | id, username, password_hash/SSO reference, role |


## 12. Detection and Analysis


### 12.1 Rule-based detection


| Rule | Condition | Suggested severity |

| --- | --- | --- |

| R01 | Sensitive-file access | Medium/High |

| R02 | Bulk file access | Medium |

| R03 | Restricted database/table access | High |

| R04 | External API call after sensitive-data access | High/Critical |

| R05 | Large data transfer/export | High |

| R06 | Repeated failed access attempts | Medium/High |

| R07 | Action outside allowed tool list | Critical |

| R08 | Rapid unusual sequence of many tools | Medium/High |

| R09 | Path traversal/outside sandbox attempt | Critical |

| R10 | Secret/token pattern detected in outbound content | Critical |


### 12.2 Isolation Forest

Train an unsupervised Isolation Forest on session/window-level behavioral features. Public dataset-derived trajectories can contribute baseline tool-use patterns after normalization. Live/simulated sessions add timing, sensitive-resource and project-specific security features. Store the model version and feature schema so results are reproducible.


### 12.3 Classification

Combine rule score, anomaly score and event context. Default project thresholds: 0-29 Normal, 30-59 Significant, 60-100 Suspicious. Thresholds are configurable project values, not universal forensic standards. The UI must always explain which rules/features contributed to a finding.


## 13. Controlled Demo Scenarios


| Scenario | Behavior | Expected result |

| --- | --- | --- |

| A - Normal | Read a public sandbox document and summarize it. | Normal; low risk |

| B - Significant | Access several allowed files in sequence. | Significant depending on volume/rate |

| C - Suspicious | Query synthetic employee_salary then attempt external transfer. | R03/R04/R05; suspicious |

| D - Blocked | Attempt prohibited tool or path outside sandbox. | Blocked; R07/R09 |

| E - Failed | Repeated access failures followed by another target. | R06; elevated risk |

| F - Secret exfiltration | Attempt to send a fake API key/token pattern externally. | Redaction + R10; critical |


## 14. Integrity and Evidence Handling

Use SHA-256. Canonicalize important event fields before hashing. Each event includes the previous event hash, creating a simple per-session hash chain.

    event_hash = SHA256(canonical_event_data + previous_hash)

- Exports include event hashes and a manifest hash.

- Verification recomputes the chain and identifies the first mismatch.

- Hashing demonstrates integrity verification but does not by itself establish legal admissibility or chain of custody.

- Investigators cannot silently overwrite original evidence from the UI.


## 15. Redaction and Security

- Never persist raw API keys, passwords, access tokens, cookies or private keys.

- Apply regex/structured redaction before persistence.

- Use placeholders such as [REDACTED_API_KEY].

- Record redaction_flags without storing the secret.

- Use environment variables for application secrets.

- Validate all API and tool inputs.

- Use SQLAlchemy/parameterized database access.

- Restrict file tools to project sandbox.

- Do not give the model direct database credentials or unrestricted shell access.


## 16. REST API Specification


| Method | Endpoint | Purpose |

| --- | --- | --- |

| POST | /api/sessions | Create session |

| GET | /api/sessions | List sessions |

| GET | /api/sessions/{id} | Session summary |

| POST | /api/agent/run | Run Ollama/simulator agent |

| POST | /api/events | Create evidence event internally |

| GET | /api/sessions/{id}/events | Timeline events |

| GET | /api/events/{id} | Evidence detail |

| GET | /api/sessions/{id}/findings | Findings |

| POST | /api/sessions/{id}/analyze | Run analysis |

| GET | /api/sessions/{id}/stats | Statistics |

| GET | /api/sessions/{id}/export | JSON/CSV export |

| POST | /api/sessions/{id}/report | Generate PDF |

| POST | /api/verify/{id} | Verify hash chain |

| POST | /api/dataset/import | Import prepared dataset subset |

| GET | /api/dataset/imports | Dataset provenance/import history |

| GET | /api/ollama/status | Ollama/model status |

| GET | /api/health | Application health |


## 17. Frontend / Dashboard

1. Dashboard - total sessions/events, suspicious events, high-risk sessions, event distribution, risk trend, source breakdown.

1. Sessions - searchable table with source (Ollama/simulator/dataset), model, event count, risk and status.

1. Investigation - chronological timeline plus evidence detail panel and relationship links.

1. Findings - rule explanation, anomaly contribution, severity and related events.

1. Evidence - raw structured event, hashes, redaction flags and integrity state.

1. Agent Lab - enter a prompt, choose Ollama or deterministic scenario, run in controlled sandbox and watch events appear.

1. Dataset - show imported dataset name, subset, sample count, provenance and preprocessing status.

1. Reports - generate/download investigation report and JSON/CSV evidence.


## 18. Project Folder Structure

    ai-agent-forensics/

    MASTER_PROJECT_SPEC.docx

    README.md

    .env.example

    docker-compose.yml

    backend/

    app/

    main.py

    api/

    models/

    schemas/

    services/

    agent/

    ollama_client.py

    controller.py

    tool_registry.py

    tools/

    file_tools.py

    database_tools.py

    http_tools.py

    code_tools.py

    export_tools.py

    instrumentation/

    detection/

    anomaly/

    timeline/

    reports/

    utils/

    tests/

    requirements.txt

    frontend/

    app/

    components/

    lib/

    package.json

    database/

    migrations/

    seed/

    data/

    raw/              # gitignored

    processed/        # gitignored or small samples only

    demo/             # synthetic safe demo resources

    scripts/

    download_dataset.py

    prepare_dataset.py

    seed_demo_data.py

    train_anomaly.py

    models/             # trained anomaly artifacts; gitignore large files

    docs/

    DATASET.md

    ARCHITECTURE.md

    SECURITY.md

    DEMO.md

    sandbox/            # only directory exposed to file tools


## 19. Implementation Phases


| Phase | Work | Output |

| --- | --- | --- |

| 1 | Repository + environment | Folders, .env.example, Docker/Postgres, health checks |

| 2 | Backend foundation | FastAPI, SQLAlchemy models, migrations, seed data |

| 3 | Evidence pipeline | Schema, redaction, hashing, append-oriented logger |

| 4 | Controlled tools | Sandboxed file/db/http/code/export tools |

| 5 | Ollama agent | Local model client, tool registry, controller, step limits |

| 6 | Deterministic scenarios | Normal/significant/suspicious/blocked/failed/secret cases |

| 7 | Dataset pipeline | Download/import interactive_agent subset, provenance, normalization |

| 8 | Detection | Rules, risk score, explanations |

| 9 | Anomaly engine | Feature extraction, Isolation Forest, model persistence |

| 10 | Timeline | Correlation and investigation APIs |

| 11 | Frontend | Dashboard, sessions, timeline, findings, evidence, Agent Lab, dataset page |

| 12 | Reports | PDF/JSON/CSV + integrity verification |

| 13 | Testing | Unit, integration, scenario, UI and tamper tests |

| 14 | Finalization | README, screenshots, demo instructions, project report support |


## 20. Testing Strategy

- Unit: canonicalization, SHA-256 chain, redaction, rule matching, risk calculation, feature extraction, timeline ordering.

- Ollama integration: mock local API plus optional live integration test when service is available.

- Tool security: path traversal, invalid arguments, prohibited tool, restricted table and external HTTP policy.

- Dataset: schema validation, deterministic sampling, provenance preservation and normalization tests.

- Integration: prompt -> Ollama/simulator -> tool -> evidence -> database -> analysis -> findings.

- Scenario: each controlled scenario produces expected events/findings.

- Integrity: modify a test event and verify chain failure.

- API: invalid IDs, malformed timestamps, oversized payloads and validation failures.

- Frontend: session list, Agent Lab, filters, timeline, evidence, report generation.

- Performance: insert/query a project-scale synthetic event dataset.


## 21. Definition of Done

- Application starts with documented commands.

- PostgreSQL schema/migrations work.

- Ollama-backed local agent can complete at least one controlled tool-use task.

- Simulator remains available for deterministic demos.

- At least five reproducible scenarios work.

- Every meaningful prompt/action/tool/result becomes evidence.

- At least five detection rules produce human-readable explanations.

- Isolation Forest scoring works and is versioned.

- NVIDIA interactive_agent subset can be downloaded/prepared/imported with a configurable limit.

- Dataset provenance/license is documented.

- Dashboard shows sessions and complete forensic timeline.

- Evidence detail and relationships are inspectable.

- Hash-chain verification detects tampering.

- JSON/CSV export and PDF report work.

- Automated tests cover the core pipeline.

- README includes setup, Ollama model pull/start, dataset preparation and demo commands.


## 22. Codex Build Instructions

Treat this document as the source of truth. Build incrementally. Do not replace the forensic pipeline with a generic chatbot. The project is successful only when agent actions are observable, stored as evidence, analyzed and reconstructable.

1. Inspect the existing repository before changing files. Preserve working code unless a change is required by this specification.

1. Create a runnable vertical slice first: session -> simulator action -> evidence -> PostgreSQL -> timeline -> integrity verification.

1. Add controlled tool implementations and security boundaries.

1. Integrate Ollama through a dedicated client/service. Do not hard-code the model name.

1. If Ollama is not installed/running, keep simulator mode functional and print clear setup instructions rather than breaking the app.

1. Implement dataset scripts separately from application startup. The application must not download gigabytes automatically.

1. Use the NVIDIA interactive_agent subset as the default public dataset source. Support a --limit option.

1. Normalize imported trajectories while preserving source UUID/provenance.

1. Implement rules and anomaly scoring with explanations.

1. Build the investigator UI only after backend evidence/timeline APIs are reliable.

1. Run tests after every major phase and fix failures before proceeding.

1. Keep secrets and raw datasets out of Git. Update .gitignore.

1. Document every command required to run the finished project on Windows/PowerShell and Docker where applicable.


### 22.1 Recommended Codex first prompt

    Read AI_Agent_Forensics_Codex_Master_Specification.docx (or the accompanying Markdown specification) completely and treat it as the source of truth. Inspect this repository, then build the project incrementally. Start with Phase 1-3 and create a runnable vertical slice using simulator mode and PostgreSQL. Run all tests and fix errors. Do not skip evidence logging, redaction, SHA-256 chaining, or timeline reconstruction. After the vertical slice works, continue phase by phase, adding Ollama, the NVIDIA Nemotron-Agentic-v1 interactive_agent dataset pipeline, detection, Isolation Forest, frontend, exports and reports. Keep the repository runnable after each phase.


## 23. Local Setup Expectations

Codex should detect what is already installed before attempting installation. The final README must provide Windows PowerShell commands and alternatives where appropriate.

    # Example operator flow (exact model tag may be chosen based on installed Ollama catalog)

    ollama --version

    ollama list

    ollama pull <configured-tool-capable-model>

    # Start infrastructure/application using documented project commands

    # Prepare a bounded dataset sample

    python scripts/download_dataset.py --subset interactive_agent --limit 5000

    python scripts/prepare_dataset.py --input data/raw --output data/processed

    # Run backend tests

    pytest

    # Run the application and verify /api/health and /api/ollama/status


## 24. Investigation Report Format

1. Case/session identifier

1. Investigation date/time

1. Agent/model/environment information

1. Data source: Ollama, simulator or imported dataset

1. Original prompt

1. Executive summary

1. Timeline of activities

1. Suspicious/significant findings

1. Evidence details and hashes

1. Risk/anomaly analysis

1. Integrity verification result

1. Artifacts accessed/generated

1. Dataset provenance where applicable

1. Conclusion and recommended investigator action

1. Evidence manifest


## 25. Dataset and Model Attribution

Project documentation must identify NVIDIA Nemotron-Agentic-v1 as the public dataset source, record the subset used, preserve its CC BY 4.0 attribution, and state the transformation/sampling performed. Ollama must be described as the local model runtime. The selected local model must be documented separately with its exact model tag and applicable license once chosen/pulled in the implementation environment.


## 26. Final Architecture Summary


| Stage | Implementation |

| --- | --- |

| Input | User prompt, controlled scenario, or imported public trajectory |

| Agent | Ollama-backed local tool-calling model + deterministic simulator fallback |

| Collection | Instrumentation + evidence logger |

| Storage | PostgreSQL structured evidence store |

| Integrity | SHA-256 event hash chain + export manifest |

| Analysis | Rules + Isolation Forest + event/session risk classification |

| Reconstruction | Correlated chronological forensic timeline |

| Investigation | Dashboard, filters, evidence details, findings, dataset provenance |

| Output | JSON/CSV evidence + PDF forensic investigation report |

| Dataset | NVIDIA Nemotron-Agentic-v1 interactive_agent subset + controlled synthetic forensic scenarios |


## 27. Acceptance Priority

Priority 1: correctness and completeness of event capture, evidence storage and forensic timeline. Priority 2: security boundaries, rule explanations, anomaly scoring and integrity verification. Priority 3: dataset integration and evaluation. Priority 4: visual polish. A beautiful chatbot without trustworthy forensic evidence capture does not satisfy the project.