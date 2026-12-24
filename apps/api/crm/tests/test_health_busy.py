"""`busy` de /api/health : bloque la mise à jour tant qu'une opération tourne."""

import threading

import pytest
from httpx import ASGITransport, AsyncClient

from crm.server import STATE, app, submit_job


async def _busy() -> bool:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.get(
            "/api/health", headers={"Authorization": "Bearer testtoken"}
        )
        assert res.status_code == 200
        return res.json()["busy"]


def _wait_worker_idle() -> None:
    """Vide l'exécuteur (un seul thread) : les opérations précédentes sont finies."""
    STATE.executor.submit(lambda: None).result(timeout=30)


@pytest.mark.asyncio
async def test_not_busy_when_idle(test_db):
    _wait_worker_idle()  # l'exécuteur est partagé : un autre test a pu y laisser un job
    assert await _busy() is False


@pytest.mark.asyncio
async def test_busy_until_job_ends_even_if_client_disconnected(test_db):
    release = threading.Event()
    try:
        job_id = submit_job(lambda report: release.wait(5))
        STATE.jobs._queues.pop(job_id)  # ce que fait stream() quand l'écran se ferme
        assert await _busy() is True
    finally:
        release.set()
    _wait_worker_idle()
    assert await _busy() is False


@pytest.mark.asyncio
async def test_not_busy_after_job_error(test_db):
    def fail(report):
        raise RuntimeError("Word indisponible")

    submit_job(fail)
    _wait_worker_idle()
    assert await _busy() is False
