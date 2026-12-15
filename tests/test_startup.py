from __future__ import annotations

import asyncio
from unittest.mock import patch

from harborvision.main import app, lifespan


def test_lifespan_does_not_run_schema_or_seed_mutations() -> None:
    async def enter_and_exit() -> None:
        async with lifespan(app):
            pass

    with patch("harborvision.main.seed_database", create=True) as seed_database, patch("harborvision.main.Base", create=True) as base:
        asyncio.run(enter_and_exit())

    seed_database.assert_not_called()
    base.metadata.create_all.assert_not_called()
