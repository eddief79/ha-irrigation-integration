"""Test fixtures."""

import asyncio

import pytest
import pytest_socket


@pytest.fixture
def event_loop():
    """Create a Windows selector event loop for tests."""
    pytest_socket.enable_socket()
    loop = asyncio.SelectorEventLoop()
    yield loop
    loop.close()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_setup() -> None:
    """Keep sockets available while Home Assistant creates its event loop."""
    yield
    pytest_socket.enable_socket()
