import sys
from pathlib import Path

import asyncio
import pytest
from httpx import ASGITransport, AsyncClient


BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))


@pytest.fixture
def api_requests():
    from app.main import app

    def request_sequence(requests):
      async def run():
        async with app.router.lifespan_context(app):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as session:
                return [await getattr(session, method)(path, **kwargs) for method, path, kwargs in requests]
      return asyncio.run(run())

    return request_sequence
