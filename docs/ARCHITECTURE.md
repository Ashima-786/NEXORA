# NEXORA System Architecture

## 1. Unified Multi-Tenant Data Model
- Every primary entity uses UUID primary keys (`sqlalchemy.Uuid`) and strict `organization_id` tenant scoping.
- Core models: `User`, `UserProfile`, `Organization`, `OrganizationMembership`, `RefreshToken`, `UserSecurityToken`, `Conversation`, `Message`, `AIAgent`, `AgentConfiguration`, `AgentTask`, `TaskExecutionLog`, `Memory`, `KnowledgeDocument`, `DocumentEmbedding`, `Simulation`, `SimulationScenario`, `ResearchSession`, `ResearchSource`, `CreationArtifact`, `AutomationWorkflow`, `WorkflowExecution`, `ConnectedIntegration`, `Notification`, `AuditLog`, `Subscription`, `UsageRecord`.

## 2. Central Intelligence Engine (`backend/app/orchestration/intelligence_graph.py`)
Built on **LangGraph `StateGraph`** with `MemorySaver` checkpointing:
1. **UNDERSTAND**: Queries tenant-isolated vector memory and knowledge chunks; selects specialized agents (`personal`, `research`, `coding`, `planning`, `prediction`, `knowledge`, `automation`, `security`, `verification`).
2. **SIMULATE**: Evaluates risk posture and human approval checkpoints.
3. **PLAN**: Persists a structured sequential/parallel execution plan on `AgentTask.plan_json`.
4. **EXECUTE**: Dispatches authorized agents via the provider-independent AI abstraction (`Gemini`, `OpenAI`, `Ollama`). If no provider is configured, explicitly reports configuration instructions instead of generating fake responses.
5. **VERIFY**: Checks grounding references and error states, attaching transparent verification status (`verified`, `partial`, `provider_unconfigured`).
6. **LEARN**: Stores distilled session insights back to `Memory` and records token telemetry in `UsageRecord`.

## 3. Security & Access Control
- **Password Hashing**: Argon2id via `argon2-cffi`.
- **Tokens**: Short-lived HS256 JWT access tokens + database-persisted refresh tokens with rotation and reuse detection.
- **Credential Storage**: Provider API keys are encrypted at rest with Fernet (`cryptography`) and always returned masked (`sk-t...9999`) to the frontend.
- **Automation Gates**: Workflows containing sensitive actions (`send_email`, `make_purchase`, `modify_external_account`, `delete_files`) pause in `pending_confirmation` until explicitly confirmed by an authorized user.
