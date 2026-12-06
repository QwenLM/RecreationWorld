import asyncio
import os
import sys
from pathlib import Path

import pytest


@pytest.mark.skipif(os.name != "posix", reason="uses POSIX process groups")
def test_timeout_terminates_wrapper_and_drains_child_output(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from web.evaluation import test_runner

    node_modules = tmp_path / "node_modules"
    node_modules.mkdir()
    monkeypatch.setattr(test_runner, "_find_node_modules", lambda: node_modules)
    monkeypatch.setenv("PATH", str(tmp_path) + os.pathsep + os.environ["PATH"])

    wrapper = tmp_path / "npx"
    wrapper.write_text(
        f"#!{sys.executable}\n"
        "import subprocess, sys\n"
        "subprocess.run([sys.executable, '-c', 'import sys, time; "
        "sys.stdout.write(chr(120) * 262144); sys.stdout.flush(); time.sleep(3)'])\n",
        encoding="utf-8",
    )
    wrapper.chmod(0o700)
    spec = tmp_path / "functional.spec.ts"
    spec.write_text("// The mock Playwright process only exercises timeout cleanup.\n", encoding="utf-8")

    async def run():
        return await asyncio.wait_for(
            test_runner._run_playwright_tests([spec], "http://localhost:8100", timeout=1),
            timeout=2,
        )

    assert asyncio.run(run())["error"] == "timeout"
