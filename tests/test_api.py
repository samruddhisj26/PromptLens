import io

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from backend.database import get_session
from backend.main import create_app
from backend.models import Base


@pytest_asyncio.fixture
async def client():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    SessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async def override_get_session():
        async with SessionLocal() as session:
            yield session

    app = create_app()
    app.dependency_overrides[get_session] = override_get_session

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    await engine.dispose()


async def test_health(client):
    r = await client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


async def test_create_and_get_task(client):
    r = await client.post(
        "/tasks",
        json={
            "name": "summarize",
            "description": "Summarize",
            "model_list": ["claude-3-5-sonnet-20241022"],
            "eval_criteria": [
                {"name": "Conciseness", "criteria": "Is it short?", "weight": 1.0}
            ],
        },
    )
    assert r.status_code == 201, r.text
    task = r.json()
    assert task["id"] > 0
    assert task["name"] == "summarize"
    assert task["eval_criteria"][0]["name"] == "Conciseness"

    r = await client.get(f"/tasks/{task['id']}")
    assert r.status_code == 200
    assert r.json()["name"] == "summarize"


async def test_duplicate_task_name_returns_409(client):
    await client.post("/tasks", json={"name": "dup"})
    r = await client.post("/tasks", json={"name": "dup"})
    assert r.status_code == 409


async def test_list_tasks(client):
    await client.post("/tasks", json={"name": "t1"})
    await client.post("/tasks", json={"name": "t2"})
    r = await client.get("/tasks")
    assert r.status_code == 200
    names = [t["name"] for t in r.json()]
    assert "t1" in names and "t2" in names


async def test_update_task(client):
    r = await client.post("/tasks", json={"name": "u"})
    tid = r.json()["id"]
    r = await client.patch(f"/tasks/{tid}", json={"description": "new desc"})
    assert r.status_code == 200
    assert r.json()["description"] == "new desc"


async def test_delete_task(client):
    r = await client.post("/tasks", json={"name": "del"})
    tid = r.json()["id"]
    r = await client.delete(f"/tasks/{tid}")
    assert r.status_code == 204
    r = await client.get(f"/tasks/{tid}")
    assert r.status_code == 404


async def test_get_missing_task_404(client):
    r = await client.get("/tasks/9999")
    assert r.status_code == 404


# --- Variants ---

async def test_create_variant(client):
    t = (await client.post("/tasks", json={"name": "vtask"})).json()
    r = await client.post(
        f"/tasks/{t['id']}/variants",
        json={"name": "v1", "template_text": "Q: {{input}}"},
    )
    assert r.status_code == 201
    assert r.json()["version"] == 1
    assert r.json()["is_active"] is True


async def test_create_variant_rejects_missing_input_token(client):
    t = (await client.post("/tasks", json={"name": "vbad"})).json()
    r = await client.post(
        f"/tasks/{t['id']}/variants",
        json={"name": "v1", "template_text": "no token here"},
    )
    assert r.status_code == 400


async def test_update_variant_creates_new_version(client):
    t = (await client.post("/tasks", json={"name": "vver"})).json()
    v1 = (
        await client.post(
            f"/tasks/{t['id']}/variants",
            json={"name": "v", "template_text": "{{input}}"},
        )
    ).json()
    v2 = (
        await client.patch(
            f"/variants/{v1['id']}", json={"template_text": "{{input}}!"}
        )
    ).json()
    assert v2["version"] == 2
    assert v2["is_active"] is True
    assert v2["id"] != v1["id"]

    # old should now be inactive
    r = await client.get(f"/variants/{v1['id']}")
    assert r.json()["is_active"] is False

    # default list excludes inactive
    listed = (await client.get(f"/tasks/{t['id']}/variants")).json()
    assert len(listed) == 1
    assert listed[0]["id"] == v2["id"]


async def test_delete_variant_soft_deletes(client):
    t = (await client.post("/tasks", json={"name": "vdel"})).json()
    v = (
        await client.post(
            f"/tasks/{t['id']}/variants",
            json={"name": "v", "template_text": "{{input}}"},
        )
    ).json()
    r = await client.delete(f"/variants/{v['id']}")
    assert r.status_code == 204
    r = await client.get(f"/variants/{v['id']}")
    assert r.json()["is_active"] is False


# --- Test cases ---

async def test_create_test_case(client):
    t = (await client.post("/tasks", json={"name": "tc"})).json()
    r = await client.post(
        f"/tasks/{t['id']}/test-cases",
        json={"input": "q", "expected_output": "a", "context": "ctx"},
    )
    assert r.status_code == 201
    assert r.json()["context"] == "ctx"


async def test_list_and_count_test_cases(client):
    t = (await client.post("/tasks", json={"name": "tcl"})).json()
    for i in range(3):
        await client.post(
            f"/tasks/{t['id']}/test-cases",
            json={"input": f"q{i}", "expected_output": f"a{i}"},
        )
    listed = (await client.get(f"/tasks/{t['id']}/test-cases")).json()
    assert len(listed) == 3
    count = (await client.get(f"/tasks/{t['id']}/test-cases/count")).json()
    assert count["count"] == 3


# --- CSV import ---

async def test_import_csv(client):
    t = (await client.post("/tasks", json={"name": "csvi"})).json()
    csv = "input,expected_output,context\nq1,a1,c1\nq2,a2,\n"
    files = {"file": ("test.csv", io.BytesIO(csv.encode()), "text/csv")}
    r = await client.post(f"/tasks/{t['id']}/import-csv", files=files)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["imported"] == 2
    assert body["has_context"] is True
    assert body["has_retrieval_context"] is False

    listed = (await client.get(f"/tasks/{t['id']}/test-cases")).json()
    assert len(listed) == 2


async def test_import_csv_with_retrieval_context(client):
    t = (await client.post("/tasks", json={"name": "rag"})).json()
    csv = "input,expected_output,retrieval_context\nq,a,doc1|doc2\n"
    files = {"file": ("rag.csv", io.BytesIO(csv.encode()), "text/csv")}
    r = await client.post(f"/tasks/{t['id']}/import-csv", files=files)
    assert r.status_code == 200
    body = r.json()
    assert body["has_retrieval_context"] is True

    tcs = (await client.get(f"/tasks/{t['id']}/test-cases")).json()
    assert tcs[0]["retrieval_context"] == ["doc1", "doc2"]


async def test_import_csv_bad_format_400(client):
    t = (await client.post("/tasks", json={"name": "bad"})).json()
    files = {"file": ("bad.csv", io.BytesIO(b"foo,bar\n1,2\n"), "text/csv")}
    r = await client.post(f"/tasks/{t['id']}/import-csv", files=files)
    assert r.status_code == 400
    assert "missing required columns" in r.json()["detail"]
