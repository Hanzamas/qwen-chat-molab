import os
import sys
import tempfile
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import fake_server  # noqa: E402

_SRV = fake_server.start()
_WORK = tempfile.mkdtemp(prefix="qchat-test-")
os.environ.update(QCHAT_CORE=str(ROOT / "core" / "qcm_core.json"), QCHAT_WORK=_WORK, QCHAT_BASE_URL=f"http://127.0.0.1:{_SRV.server_address[1]}/v1", HF_TOKEN="",
                  QCHAT_EMBED_URL="http://127.0.0.1:9", QCHAT_RERANK_URL="http://127.0.0.1:9", QCHAT_IDLE="0",
                  QCHAT_STATE_CHECK="0", QCHAT_LANG_REWRITE="0")
# The widget's commands run where they arrive and history events show at once (test_speed_widget.py turns the
# command worker and the coalescing on where it tests them).
os.environ.update(QCHAT_CMD_THREAD="0", QCHAT_HIST_GAP="0")


@pytest.fixture(scope="session")
def nb():
    from qwen_chat_molab import app
    _, defs = app.run()
    return defs


@pytest.fixture(scope="session")
def fake():
    return fake_server.STATE


@pytest.fixture(autouse=True)
def _phase3_fresh(request):
    """The tuned thresholds, the prompt versions' counts and the bench's runs are global (meta): a test that loads the
    notebook starts without them, so one test's bosses never move another's thresholds."""
    if "nb" in request.fixturenames:
        store = request.getfixturevalue("nb")["STORE"]
        for key in ("learn_tuning", "learn_bandit", "learn_bench"):
            store.meta_set(key, None)
    yield


class Events:
    def __init__(self):
        self.items = []

    def __call__(self, kind, payload=None):
        self.items.append((kind, payload))

    def of(self, kind):
        return [p for k, p in self.items if k == kind]


@pytest.fixture()
def engine(nb):
    ev = Events()
    eng = nb["Engine"](emit=ev)
    eng.events = ev
    yield eng


def wait_idle(engine, timeout=30):
    end = time.time() + timeout
    time.sleep(0.05)
    while time.time() < end:
        if not engine.busy:
            return
        time.sleep(0.05)
    raise TimeoutError("engine masih sibuk")
