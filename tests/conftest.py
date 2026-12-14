import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from vt import agents  # noqa: E402
from vt.drive import Drive  # noqa: E402
from vt.runner import Chat  # noqa: E402
from vt.schedule import load_sets  # noqa: E402
from vt.scoring import Scorer  # noqa: E402


@pytest.fixture(scope="session")
def drive():
    return Drive()


@pytest.fixture(scope="session")
def sets():
    return load_sets()


@pytest.fixture(scope="session")
def scorer(drive):
    return Scorer(drive.files)


@pytest.fixture(scope="session")
def oracle(sets):
    return agents.Oracle(sets)


@pytest.fixture
def play(drive, scorer, sets, oracle):
    """play(behaviour, group=9, run=1, **agent_kw) -> (ChatResult, Chat)  — one chat with a scripted fake agent."""
    def _play(behaviour, group=9, run=1, **kw):
        agent = agents.ScriptedAgent(oracle, behaviour, **kw)
        chat = Chat(agent, drive, scorer, sets, group, run)
        return chat.run(), chat
    return _play
