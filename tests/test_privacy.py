"""The privacy promise, tested: the app never connects to the internet."""

import ast
import asyncio
import os
import socket
import sys
from pathlib import Path

import pytest
from mcp import Client, StdioServerParameters

from expense_tracker import admin
from expense_tracker.config import ensure_config
from expense_tracker.server import backup_if_due, create_server
from expense_tracker.storage import Storage

SOURCE = Path(__file__).parent.parent / "src" / "expense_tracker"
NETWORK_MODULES = {
    "aiohttp", "ftplib", "http", "httpx", "imaplib", "poplib", "requests", "smtplib", "socket",
    "ssl", "telnetlib", "urllib", "urllib3", "websocket", "websockets", "xmlrpc",
}

# Installed in the test process, and in a real server process for the stdio test.
GUARD = """
import os, socket
def _blocked(*args, **kwargs):
    with open(os.environ["NETWORK_ATTEMPTS_FILE"], "a") as file:
        file.write(repr(args[1:] or args) + "\\n")
    raise OSError("network access blocked by the privacy test")
# Connections back to this same computer aren't the internet. Windows needs them, because
# Python builds its internal socket pairs on 127.0.0.1 there.
_LOOPBACK = {"127.0.0.1", "::1"}
def _leaves_computer(sock, address):
    return sock.family in (socket.AF_INET, socket.AF_INET6) and address[0] not in _LOOPBACK
_real_connect, _real_connect_ex = socket.socket.connect, socket.socket.connect_ex
def _connect(self, address, _real=_real_connect):
    return _blocked(self, address) if _leaves_computer(self, address) else _real(self, address)
def _connect_ex(self, address, _real=_real_connect_ex):
    return _blocked(self, address) if _leaves_computer(self, address) else _real(self, address)
socket.socket.connect, socket.socket.connect_ex = _connect, _connect_ex
socket.getaddrinfo = _blocked
socket.create_connection = _blocked
"""


@pytest.fixture
def no_network(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    attempts = tmp_path / "network-attempts.txt"
    monkeypatch.setenv("NETWORK_ATTEMPTS_FILE", str(attempts))
    saved = (socket.socket.connect, socket.socket.connect_ex, socket.getaddrinfo, socket.create_connection)
    exec(GUARD, {})
    try:
        yield attempts
    finally:
        socket.socket.connect, socket.socket.connect_ex, socket.getaddrinfo, socket.create_connection = saved
    assert not attempts.exists(), f"Something tried to connect: {attempts.read_text()}"


def test_the_guard_really_blocks_connections(no_network: Path) -> None:
    with pytest.raises(OSError, match="blocked"):
        socket.create_connection(("example.com", 443), timeout=1)
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock, pytest.raises(OSError, match="blocked"):
        sock.connect(("203.0.113.1", 9))
    no_network.unlink()


def test_the_guard_allows_connections_within_this_computer(no_network: Path) -> None:
    left, right = socket.socketpair()
    with left, right:
        left.sendall(b"ok")
        assert right.recv(2) == b"ok"


def test_app_code_imports_no_networking_libraries() -> None:
    found = []
    for path in SOURCE.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            names = (
                [alias.name for alias in node.names] if isinstance(node, ast.Import)
                else [node.module or ""] if isinstance(node, ast.ImportFrom)
                else []
            )
            found += [f"{path.name}: {name}" for name in names if name.split(".")[0] in NETWORK_MODULES]
    assert found == []


def run_every_tool(client: Client) -> set[str]:
    async def run() -> set[str]:
        tools = {tool.name for tool in (await client.list_tools()).tools}
        called = set()

        async def call(name: str, args: dict) -> dict:
            result = await client.call_tool(name, args)
            assert not result.is_error, (name, result.content)
            called.add(name)
            return result.structured_content

        income = (await call("add_income", {"amount": 1000, "income_type": "Salary", "received_on": "2026-05-01"}))["income"]
        expense = (await call("add_expense", {"amount": 10, "category": "Food", "occurred_on": "2026-05-01", "funded_by_income_id": income["id"]}))["expense"]
        await call("update_expense", {"expense_id": expense["id"], "note": "checked"})
        await call("list_expenses", {})
        await call("summarize", {"group_by": "day"})
        await call("delete_expense", {"expense_id": expense["id"]})
        await call("restore_expense", {"expense_id": expense["id"]})
        await call("list_categories", {})
        await call("manage_categories", {"action": "create", "name": "Pets"})
        await call("export_csv", {})
        await call("export_csv", {"kind": "income"})
        await call("backup_status", {})
        await call("list_income", {})
        await call("update_income", {"income_id": income["id"], "note": "checked"})
        spare = (await call("add_income", {"amount": 5, "income_type": "Bonus", "received_on": "2026-05-02"}))["income"]
        await call("delete_income", {"income_id": spare["id"]})
        await call("restore_income", {"income_id": spare["id"]})
        await call("summarize_income", {})
        await call("cash_flow", {})
        await call("list_income_types", {})
        await call("manage_income_types", {"action": "create", "name": "Freelance"})
        assert called == tools, f"Tools not covered by this test: {tools - called}"
        return called

    async def connect_and_run() -> set[str]:
        async with client:
            return await run()

    return asyncio.run(connect_and_run())


def test_every_tool_and_startup_step_works_offline(storage: Storage, no_network: Path) -> None:
    ensure_config(storage.settings)
    backup_if_due(storage.settings)
    run_every_tool(Client(create_server(storage)))


def test_admin_commands_work_offline(storage: Storage, no_network: Path, monkeypatch) -> None:
    monkeypatch.setenv("EXPENSE_DB_PATH", str(storage.settings.db_path))
    monkeypatch.setattr("expense_tracker.backup._notify_failure", lambda: None)
    for command in (["init"], ["backup", "--force"], ["status"]):
        assert admin.main(command) == 0, command


def test_real_server_process_works_offline(tmp_path: Path) -> None:
    attempts = tmp_path / "network-attempts.txt"
    start = GUARD + "\nfrom expense_tracker.server import main\nmain()\n"
    params = StdioServerParameters(
        command=sys.executable,
        args=["-c", start],
        env={**os.environ, "EXPENSE_DB_PATH": str(tmp_path / "data" / "expenses.db"), "NETWORK_ATTEMPTS_FILE": str(attempts)},
    )
    run_every_tool(Client(params))
    assert not attempts.exists(), f"The server tried to connect: {attempts.read_text()}"
