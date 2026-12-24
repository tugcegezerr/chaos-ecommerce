from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parent

@pytest.hookimpl(tryfirst=True)
def pytest_configure(config):
    # Keep scratch data under the project root, whatever directory pytest runs from.
    if config.option.basetemp is None:
        (ROOT/"local").mkdir(exist_ok=True)
        config.option.basetemp = str(ROOT/"local/pytest-scratch")
