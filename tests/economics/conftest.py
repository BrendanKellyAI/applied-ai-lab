import pytest

from lab.economics.results import load_inputs


@pytest.fixture(scope="session")
def inputs():
    return load_inputs()
