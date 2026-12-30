"""Tests for CLI --version introspection across Duplex entry points (DUPLEX-036)."""
from __future__ import annotations

import shutil
import subprocess
import sys
from importlib import metadata

import duplex


def test_version_info_reports_source_and_metadata():
    info = duplex.version_info()
    assert info["source"] == duplex.__version__ == "0.11.0"
    try:
        expected_meta = metadata.version("subactor-duplex")
    except metadata.PackageNotFoundError:
        expected_meta = "uninstalled"
    assert info["metadata"] == expected_meta


def test_module_cli_version_flags():
    for module in ("duplex", "studio"):
        res = subprocess.run(
            [sys.executable, "-m", module, "--version"],
            capture_output=True,
            text=True,
            check=True,
        )
        out = res.stdout.strip()
        assert "0.11.0" in out
        assert "source=0.11.0" in out
        assert "metadata=" in out


def test_installed_console_scripts_expose_version():
    found = [name for name in ("registry-duplex", "registry-studio", "subactor-duplex") if shutil.which(name)]
    for name in found:
        res = subprocess.run([name, "--version"], capture_output=True, text=True, check=True)
        out = res.stdout.strip()
        assert name in out
        assert "source=0.11.0" in out
        assert "metadata=" in out
