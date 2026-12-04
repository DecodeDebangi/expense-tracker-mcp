import asyncio
import re
from pathlib import Path

from mcp import Client

from expense_tracker.server import create_server
from expense_tracker.storage import Storage

README = Path(__file__).parent.parent / "README.md"


def test_readme_documents_every_tool(storage: Storage) -> None:
    async def tool_names() -> set[str]:
        async with Client(create_server(storage)) as client:
            return {tool.name for tool in (await client.list_tools()).tools}

    section = README.read_text().split("## Tools", 1)[1].split("\n## ", 1)[0]
    documented = set(re.findall(r"`([a-z_]+)`", section))
    assert documented == asyncio.run(tool_names())
