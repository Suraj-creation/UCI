"""Pure provider configuration must not activate speech adapter dependencies."""

import json
import os
from pathlib import Path
import subprocess
import sys


def test_provider_config_import_does_not_load_adapters_spawn_or_connect(tmp_path):
    home = tmp_path / "empty-native-home"
    home.mkdir()
    allowed = {
        "PATH",
        "SYSTEMROOT",
        "WINDIR",
        "SYSTEMDRIVE",
        "COMSPEC",
        "PATHEXT",
        "TEMP",
        "TMP",
        "LANG",
        "LC_ALL",
    }
    env = {name: value for name, value in os.environ.items() if name.upper() in allowed}
    env.update(
        DEEPTUTOR_HOME=str(home),
        PYTHONPATH=str(Path(__file__).resolve().parents[2]),
        PYTHONDONTWRITEBYTECODE="1",
        PYTHONIOENCODING="utf-8",
    )
    script = """
import importlib.abc, json, sys
class NoSpeechExecutors(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname == "aiohttp" or fullname.startswith("aiohttp.") or fullname.startswith("deeptutor.services.voice.adapters"):
            raise AssertionError("pure configuration loaded a speech executor")
sys.meta_path.insert(0, NoSpeechExecutors())
def no_effect(event, args):
    if event in {"subprocess.Popen", "os.system", "os.posix_spawn", "os.fork", "socket.connect", "socket.sendto"}:
        raise AssertionError("pure configuration attempted an external action")
sys.addaudithook(no_effect)
from deeptutor.services.config import provider_runtime
from deeptutor.services import voice
assert callable(provider_runtime.resolve_tts_runtime_config)
assert callable(voice.synthesize_speech) and callable(voice.transcribe_audio)
assert callable(voice.get_tts_adapter) and callable(voice.get_stt_adapter)
assert "deeptutor.services.voice.adapters" not in sys.modules and "aiohttp" not in sys.modules
print(json.dumps({"configuration_import": "pure", "voice_facade": "available"}))
"""
    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=home,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert any(
        json.loads(line) == {"configuration_import": "pure", "voice_facade": "available"}
        for line in result.stdout.splitlines()
        if line.startswith("{")
    )
