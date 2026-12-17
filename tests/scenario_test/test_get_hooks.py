import importlib
import json
import runpy
import subprocess
import sys
from unittest.mock import patch

from slack_cli_hooks.hooks import get_hooks, get_manifest, start


class TestGetHooks:
    def setup_method(self):
        cli_args = [get_hooks.__file__, "--protocol", "message-boundaries", "--boundary", ""]
        self.argv_mock = patch.object(sys, "argv", cli_args)
        self.argv_mock.start()

    def teardown_method(self):
        self.argv_mock.stop()

    def test_get_manifest(self, capsys):
        runpy.run_path(get_hooks.__file__, run_name="__main__")

        out, err = capsys.readouterr()
        json_response = json.loads(out)
        assert err == ""
        assert "hooks" in json_response
        assert get_manifest.__name__ in json_response["hooks"]["get-manifest"]

    def test_start(self, capsys):
        runpy.run_path(get_hooks.__file__, run_name="__main__")

        out, err = capsys.readouterr()
        json_response = json.loads(out)
        assert err == ""
        assert "hooks" in json_response
        assert start.__name__ in json_response["hooks"]["start"]


class TestGetHooksShell:
    def teardown_method(self):
        importlib.reload(get_hooks)

    def test_hook_command_runs_from_a_path_with_an_apostrophe(self, tmp_path):
        folder = tmp_path / "o'brien app"
        folder.mkdir()
        if sys.platform == "win32":
            executable = folder / "python.cmd"
            executable.write_text("@echo %*\n")
            shell = ["powershell", "-Command"]
        else:
            executable = folder / "python"
            executable.write_text('#!/bin/sh\necho "$@"\n')
            executable.chmod(0o755)
            shell = ["sh", "-c"]

        with patch.object(sys, "executable", str(executable)):
            importlib.reload(get_hooks)
            command = get_hooks.hooks_payload["hooks"]["doctor"]
        result = subprocess.run([*shell, command], capture_output=True, text=True)

        assert result.returncode == 0, result.stderr
        assert result.stdout.strip() == "-m slack_cli_hooks.hooks.doctor"
