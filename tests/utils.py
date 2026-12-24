import re
from pathlib import Path


def verify_name(name: str) -> None:
    """Verify the app name, based on the CMakeLists.txt

    Args:
        name (str): Name to be checked
    """

    assert name in re.findall(r'set\(APPNAME\s+"([^"]+)"\)', _read_cmakelists())


def verify_version(version: str) -> None:
    """Verify the app version, based on the CMakeLists.txt

    Args:
        Version (str): Version to be checked
    """

    match = re.search(r"project\(\S+\s+VERSION\s+(\d+\.\d+\.\d+)", _read_cmakelists())
    assert match is not None
    assert version == match.group(1)


def _read_cmakelists() -> str:
    """Read the CMakeLists.txt of the app"""

    return (Path(__file__).parent.parent.resolve() / "CMakeLists.txt").read_text(encoding="utf-8")
