"""Comprehensive integration tests for NEXORA backend APIs, auth, RBAC, and engines."""

import pytest
from httpx import AsyncClient


async def _register_user(client: AsyncClient, email: str, name: str, org: str) -> dict:
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword!123",
            "full_name": name,
            "organization_name": org,
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


@pytest.mark.asyncio
async def test_health_endpoint(client: AsyncClient) -> None:
    resp = await client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["service"] == "NEXORA"


@pytest.mark.asyncio
async def test_auth_lifecycle_and_protected_routes(client: AsyncClient) -> None:
    # Unauthenticated request must fail
    unauth = await client.get("/api/v1/users/me")
    assert unauth.status_code == 401

    reg = await _register_user(client, "alice@example.com", "Alice Mercer", "Alice Corp")
    access = reg["access_token"]
    refresh = reg["refresh_token"]
    verify_tok = reg["verification_token_preview"]
    assert verify_tok

    headers = {"Authorization": f"Bearer {access}"}
    me = await client.get("/api/v1/users/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "alice@example.com"
    assert me.json()["is_verified"] is False

    # Verify email
    v_resp = await client.post("/api/v1/auth/verify-email", json={"token": verify_tok})
    assert v_resp.status_code == 200
    me_verified = await client.get("/api/v1/users/me", headers=headers)
    assert me_verified.json()["is_verified"] is True

    # Refresh token rotation
    ref_resp = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh})
    assert ref_resp.status_code == 200
    new_access = ref_resp.json()["access_token"]
    new_refresh = ref_resp.json()["refresh_token"]
    assert new_refresh != refresh

    # Reusing old refresh token must fail
    reuse_resp = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh})
    assert reuse_resp.status_code == 401

    # Login again and test password reset
    forgot = await client.post(
        "/api/v1/auth/forgot-password", json={"email": "alice@example.com"}
    )
    assert forgot.status_code == 200
    reset_tok = forgot.json()["reset_token_preview"]
    assert reset_tok
    rst = await client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_tok, "new_password": "NewStrongPassword!456"},
    )
    assert rst.status_code == 200

    login_resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "NewStrongPassword!456"},
    )
    assert login_resp.status_code == 200
    tok = login_resp.json()["access_token"]
    assert tok != ""


@pytest.mark.asyncio
async def test_agents_intelligence_and_tenant_isolation(client: AsyncClient) -> None:
    alice = await _register_user(client, "org1@example.com", "Org One", "Alpha Org")
    bob = await _register_user(client, "org2@example.com", "Org Two", "Beta Org")

    h_alice = {"Authorization": f"Bearer {alice['access_token']}"}
    h_bob = {"Authorization": f"Bearer {bob['access_token']}"}

    # 9 specialized agents seeded
    agents_resp = await client.get("/api/v1/agents", headers=h_alice)
    assert agents_resp.status_code == 200
    agents = agents_resp.json()
    slugs = {a["slug"] for a in agents}
    assert slugs == {
        "personal",
        "research",
        "coding",
        "planning",
        "prediction",
        "knowledge",
        "automation",
        "security",
        "verification",
    }

    # Alice creates a memory & knowledge document
    mem_resp = await client.post(
        "/api/v1/memory",
        headers=h_alice,
        json={
            "scope": "project",
            "project_name": "Orion",
            "title": "Orion Launch Architecture",
            "content": "Orion uses event-driven microservices with PostgreSQL and pgvector.",
            "tags": ["orion", "architecture"],
            "permissions": "organization",
        },
    )
    assert mem_resp.status_code == 201
    mem_id = mem_resp.json()["id"]

    doc_resp = await client.post(
        "/api/v1/knowledge",
        headers=h_alice,
        json={
            "title": "Orion Security Policy",
            "filename": "security.md",
            "raw_content": "All Orion external webhooks require explicit human approval and JWT authentication.",
            "permissions": "organization",
        },
    )
    assert doc_resp.status_code == 201

    # Bob (Beta Org) must NOT see Alice's (Alpha Org) memories or documents
    bob_mems = await client.get("/api/v1/memory", headers=h_bob)
    assert bob_mems.status_code == 200
    assert all(m["id"] != mem_id for m in bob_mems.json())

    bob_docs = await client.get("/api/v1/knowledge", headers=h_bob)
    assert bob_docs.status_code == 200
    assert len(bob_docs.json()) == 0

    # Semantic search & knowledge graph for Alice
    search_resp = await client.post(
        "/api/v1/memory/search",
        headers=h_alice,
        json={"query": "Orion PostgreSQL pgvector"},
    )
    assert search_resp.status_code == 200
    assert len(search_resp.json()) >= 1

    graph_resp = await client.get("/api/v1/memory/graph", headers=h_alice)
    assert graph_resp.status_code == 200
    assert len(graph_resp.json()["nodes"]) >= 1

    # Central Intelligence execution without configured provider returns explicit notice (never fake AI)
    intel_resp = await client.post(
        "/api/v1/intelligence/execute",
        headers=h_alice,
        json={
            "prompt": "Plan the Orion launch security architecture",
            "workflow_mode": "sequential",
        },
    )
    assert intel_resp.status_code == 200
    intel = intel_resp.json()
    assert intel["provider_configured"] is False
    assert "not configured" in intel["assistant_message"]["content"].lower()
    assert intel["verification_status"] == "provider_unconfigured"


@pytest.mark.asyncio
async def test_simulation_research_automation_and_security_masking(
    client: AsyncClient,
) -> None:
    user = await _register_user(client, "founder@example.com", "Founder User", "Founder Labs")
    headers = {"Authorization": f"Bearer {user['access_token']}"}

    # Future Lab simulation
    sim_resp = await client.post(
        "/api/v1/simulations",
        headers=headers,
        json={
            "title": "Q3 SaaS Expansion",
            "description": "Evaluate infrastructure cost vs ARR growth",
            "domain": "saas_growth",
            "assumptions": ["Steady enterprise churn under 3%"],
            "parameters": {
                "initial_value": 150000,
                "monthly_growth_rate": 0.08,
                "monthly_cost": 18000,
                "volatility": 0.15,
                "horizon_months": 12,
                "adoption_rate": 0.3,
            },
            "include_ai_analysis": True,
        },
    )
    assert sim_resp.status_code == 201
    sim = sim_resp.json()
    assert len(sim["scenarios"]) == 4
    assert "not guaranteed" in sim["uncertainty_note"].lower()

    export_resp = await client.get(f"/api/v1/simulations/{sim['id']}/export", headers=headers)
    assert export_resp.status_code == 200
    assert "Q3 SaaS Expansion" in export_resp.text

    # Research session
    res_resp = await client.post(
        "/api/v1/research",
        headers=headers,
        json={"topic": "Zero-trust agent orchestration", "objective": "Evaluate safety gates"},
    )
    assert res_resp.status_code == 201
    assert len(res_resp.json()["research_plan"]) >= 3

    # Automation Hub sensitive confirmation gate
    wf_resp = await client.post(
        "/api/v1/automation",
        headers=headers,
        json={
            "name": "Send Weekly Executive Digest",
            "trigger_type": "manual",
            "actions": [
                {
                    "type": "send_email",
                    "label": "Email executive digest",
                    "is_sensitive": True,
                }
            ],
            "requires_confirmation": True,
        },
    )
    assert wf_resp.status_code == 201
    wf_id = wf_resp.json()["id"]

    exec_unconfirmed = await client.post(
        f"/api/v1/automation/{wf_id}/execute",
        headers=headers,
        json={"confirmed": False},
    )
    assert exec_unconfirmed.status_code == 200
    exec_data = exec_unconfirmed.json()
    assert exec_data["status"] == "pending_confirmation"

    exec_confirmed = await client.post(
        f"/api/v1/automation/executions/{exec_data['id']}/confirm",
        headers=headers,
    )
    assert exec_confirmed.status_code == 200
    assert exec_confirmed.json()["status"] == "completed"

    # Security provider config must mask keys and never expose raw secret
    secret_key = "sk-test-super-secret-value-9999"
    put_prov = await client.put(
        "/api/v1/security/providers",
        headers=headers,
        json={
            "provider_name": "openai",
            "api_key": secret_key,
            "default_model": "gpt-4o-mini",
            "is_enabled": True,
            "is_default": True,
        },
    )
    assert put_prov.status_code == 200
    prov_json = put_prov.json()
    assert prov_json["is_configured"] is True
    assert secret_key not in str(prov_json)
    assert prov_json["masked_key"] == "sk-t...9999"

    # Dashboard overview & usage summary
    dash = await client.get("/api/v1/dashboard/overview", headers=headers)
    assert dash.status_code == 200
    assert dash.json()["simulations_count"] >= 1
    assert dash.json()["workflows_count"] >= 1


@pytest.mark.asyncio
async def test_streaming_task_approval_memory_edit_and_org_rbac(
    client: AsyncClient,
) -> None:
    owner = await _register_user(client, "owner@example.com", "Owner One", "Owner Org")
    member = await _register_user(client, "member@example.com", "Member Two", "Member Org")

    h_owner = {"Authorization": f"Bearer {owner['access_token']}"}
    h_member = {"Authorization": f"Bearer {member['access_token']}"}

    # Owner creates a second workspace and switches to it via X-Organization-Id
    new_org = await client.post(
        "/api/v1/organizations",
        headers=h_owner,
        json={"name": "Secondary Lab"},
    )
    assert new_org.status_code == 201
    sec_org_id = new_org.json()["id"]
    h_owner_sec = {**h_owner, "X-Organization-Id": sec_org_id}

    # Add member user as org_member to Secondary Lab
    add_m = await client.post(
        "/api/v1/organizations/current/members",
        headers=h_owner_sec,
        json={"email": "member@example.com", "role": "org_member"},
    )
    assert add_m.status_code == 201

    # org_member must be blocked from updating agent config (403), while org_owner succeeds (200)
    h_member_sec = {**h_member, "X-Organization-Id": sec_org_id}
    forbidden_cfg = await client.patch(
        "/api/v1/agents/coding/config",
        headers=h_member_sec,
        json={"custom_instructions": "Unauthorized edit"},
    )
    assert forbidden_cfg.status_code == 403

    allowed_cfg = await client.patch(
        "/api/v1/agents/coding/config",
        headers=h_owner_sec,
        json={"custom_instructions": "Prefer typed Python 3.12"},
    )
    assert allowed_cfg.status_code == 200
    assert allowed_cfg.json()["custom_instructions"] == "Prefer typed Python 3.12"

    # Memory create -> PATCH update -> Knowledge document chunk search
    mem = await client.post(
        "/api/v1/memory",
        headers=h_owner_sec,
        json={
            "scope": "project",
            "title": "Draft Spec",
            "content": "Initial draft content",
            "permissions": "organization",
        },
    )
    assert mem.status_code == 201
    mem_id = mem.json()["id"]
    upd = await client.patch(
        f"/api/v1/memory/{mem_id}",
        headers=h_owner_sec,
        json={"title": "Final Spec", "content": "Finalized pgvector semantic retrieval"},
    )
    assert upd.status_code == 200
    assert upd.json()["title"] == "Final Spec"

    await client.post(
        "/api/v1/knowledge",
        headers=h_owner_sec,
        json={
            "title": "Runbook",
            "filename": "runbook.md",
            "raw_content": "PostgreSQL pgvector indexing runs asynchronously across worker nodes.",
            "permissions": "organization",
        },
    )
    chunk_hits = await client.get(
        "/api/v1/knowledge/search",
        headers=h_owner_sec,
        params={"q": "pgvector indexing"},
    )
    assert chunk_hits.status_code == 200
    assert len(chunk_hits.json()) >= 1

    # Human approval gate on AgentTask
    gated_task = await client.post(
        "/api/v1/tasks",
        headers=h_owner_sec,
        json={
            "title": "Deploy Check",
            "objective": "Verify readiness before release",
            "workflow_mode": "sequential",
            "requires_approval": True,
        },
    )
    assert gated_task.status_code == 201
    assert gated_task.json()["status"] == "awaiting_approval"

    approved_task = await client.post(
        f"/api/v1/tasks/{gated_task.json()['id']}/approve",
        headers=h_owner_sec,
    )
    assert approved_task.status_code == 200
    assert approved_task.json()["status"] == "completed"

    # SSE Streaming endpoint works cleanly even when provider is unconfigured
    stream_resp = await client.post(
        "/api/v1/intelligence/stream",
        headers=h_owner_sec,
        json={"prompt": "Stream status check"},
    )
    assert stream_resp.status_code == 200
    assert "data:" in stream_resp.text
    assert "no ai model provider is configured" in stream_resp.text.lower()

    # Subscription upgrade
    sub_resp = await client.put(
        "/api/v1/subscriptions/current",
        headers=h_owner_sec,
        json={"plan_tier": "pro"},
    )
    assert sub_resp.status_code == 200
    assert sub_resp.json()["plan_tier"] == "pro"
    assert sub_resp.json()["monthly_token_limit"] == 5_000_000
