import subprocess
import sys

from tests.conftest import PROJECT_ROOT

FORBIDDEN = {
    "fastapi",
    "starlette",
    "pydantic",
    "pydantic_settings",
    "sqlalchemy",
    "alembic",
}


def test_domain_does_not_import_frameworks() -> None:
    """DEC-051: the domain uses only the standard library."""
    code = (
        "import sys\n"
        "import app.domain.entities, app.domain.enums, app.domain.exceptions\n"
        f"forbidden = {sorted(FORBIDDEN)!r}\n"
        "loaded = sorted(m for m in sys.modules if m.split('.')[0] in forbidden)\n"
        "print(loaded)\n"
        "sys.exit(1 if loaded else 0)\n"
    )

    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
