"""Execute with -I in a fresh test process. No user environment, lifespan or network."""

import asyncio
import json
import os
import sys
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch


def deny_network(event, _args):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto", "socket.bind"}:
        raise RuntimeError("Sonda offline")


def main():
    if not sys.flags.isolated or os.environ.get("WORK_MODE") != "test":
        raise SystemExit(2)
    root = Path(__file__).resolve().parents[2]
    sys.path[:0] = [str(root / "backend"), str(root)]
    # Windows creates its loopback wakeup pair while initializing the event loop.
    with (
        asyncio.Runner() as runner,
        redirect_stdout(StringIO()),
        patch("pydantic_settings.DotEnvSettingsSource._read_env_files", return_value={}),
    ):
        sys.addaudithook(deny_network)
        from tests.test_contracts import ContractTests
        from tools.contracts.exchange import exchange
        from tools.contracts.provider import inspect_provider
        from tools.contracts.samples import observe

        suite = unittest.defaultTestLoader.loadTestsFromTestCase(ContractTests)
        result = unittest.TestResult()
        suite.run(result)
        if result.errors or result.skipped or not result.testsRun:
            raise RuntimeError("Contratos internos indisponíveis.")
        observations = runner.run(observe())
        observations["exchange"] = runner.run(exchange())
        observations["provider"] = runner.run(inspect_provider())
        observations["internal_tests"] = result.testsRun
        observations["failed_tests"] = sorted(t.id().split(".")[-1] for t, _ in result.failures)
    sys.stdout.buffer.write(json.dumps(observations, sort_keys=True).encode())


if __name__ == "__main__":
    main()
