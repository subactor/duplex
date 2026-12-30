"""Local DSL-LM Registry duplex development harness."""
from importlib import metadata

__version__ = "0.11.0"


def version_info() -> dict[str, str]:
    """Return source and installed distribution metadata versions."""
    try:
        installed = metadata.version("subactor-duplex")
    except metadata.PackageNotFoundError:
        installed = "uninstalled"
    return {"source": __version__, "metadata": installed}


def format_version(prog: str) -> str:
    """Format CLI --version output with source and metadata parity."""
    info = version_info()
    return f"{prog} {info['source']} (source={info['source']}, metadata={info['metadata']})"
