import importlib
import sys
from unittest.mock import patch

from slack_cli_hooks.hooks import get_hooks
from slack_cli_hooks.hooks.get_hooks import hooks_payload


class TestGetHooks:
    def teardown_method(self):
        importlib.reload(get_hooks)

    def test_exec_uses_sys_executable(self):
        with patch.object(sys, "executable", "/usr/bin/python3"), patch.object(sys, "platform", "linux"):
            importlib.reload(get_hooks)
            assert get_hooks.EXEC == "'/usr/bin/python3'"

    def test_exec_uses_call_operator_on_windows(self):
        with patch.object(sys, "executable", "C:\\Python\\python.exe"), patch.object(sys, "platform", "win32"):
            importlib.reload(get_hooks)
            assert get_hooks.EXEC == "& 'C:\\Python\\python.exe'"
            assert get_hooks.hooks_payload["hooks"]["start"].startswith("& 'C:\\Python\\python.exe' ")

    def test_exec_escapes_an_apostrophe_on_windows(self):
        with patch.object(sys, "executable", "C:\\Users\\O'Brien\\python.exe"), patch.object(sys, "platform", "win32"):
            importlib.reload(get_hooks)
            assert get_hooks.EXEC == "& 'C:\\Users\\O''Brien\\python.exe'"

    def test_exec_escapes_a_curly_apostrophe_on_windows(self):
        with patch.object(sys, "executable", "C:\\Users\\O\u2019Brien\\python.exe"), patch.object(sys, "platform", "win32"):
            importlib.reload(get_hooks)
            assert get_hooks.EXEC == "& 'C:\\Users\\O\u2019\u2019Brien\\python.exe'"

    def test_exec_escapes_an_apostrophe(self):
        with patch.object(sys, "executable", "/home/o'brien/python"), patch.object(sys, "platform", "linux"):
            importlib.reload(get_hooks)
            assert get_hooks.EXEC == "'/home/o'\\''brien/python'"

    def test_exec_falls_back_to_python_when_sys_executable_is_empty(self):
        with patch.object(sys, "executable", ""):
            importlib.reload(get_hooks)
            assert get_hooks.EXEC == "python"

    def test_hooks_payload(self):
        hooks = hooks_payload["hooks"]

        assert "slack_cli_hooks.hooks.get_manifest" in hooks["get-manifest"]
        assert "slack_cli_hooks.hooks.start" in hooks["start"]
        assert "slack_cli_hooks.hooks.check_update" in hooks["check-update"]
        assert "slack_cli_hooks.hooks.doctor" in hooks["doctor"]

    def test_hooks_payload_config(self):
        config = hooks_payload["config"]

        assert config["sdk-managed-connection-enabled"] is True
        assert config["protocol-version"] == ["message-boundaries", "default"]

    def test_hooks_watch_app(self):
        config = hooks_payload["config"]
        assert config["watch"] is not None
        assert config["watch"]["app"] is not None
        assert config["watch"]["app"]["filter-regex"] == "\\.py$"
        assert config["watch"]["app"]["paths"] == ["."]

    def test_hooks_watch_manifest(self):
        config = hooks_payload["config"]
        assert config["watch"] is not None
        assert config["watch"]["manifest"] is not None
        assert config["watch"]["manifest"]["paths"] == ["manifest.json"]

    def test_hooks_runtime(self):
        runtime = hooks_payload["runtime"]

        assert runtime == "python"
