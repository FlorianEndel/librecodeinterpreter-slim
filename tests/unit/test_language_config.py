"""Language registry: this fork supports Python and bash only."""

import pytest

from src.config import languages
from src.config.languages import (
    LANGUAGES,
    get_execution_command,
    get_file_extension,
    get_language,
    get_supported_languages,
    get_user_id_for_language,
    is_supported_language,
    uses_stdin,
)


def test_only_py_and_bash():
    assert set(LANGUAGES) == {"py", "bash"}
    assert set(get_supported_languages()) == {"py", "bash"}


@pytest.mark.parametrize("code", ["js", "ts", "go", "java", "c", "cpp", "php", "rs"])
def test_other_languages_are_unsupported(code):
    assert not is_supported_language(code)
    assert get_language(code) is None


def test_python_config():
    assert get_execution_command("py") == "python3 -"
    assert get_file_extension("py") == "py"
    assert uses_stdin("py")
    assert is_supported_language("PY")


def test_bash_config():
    assert get_execution_command("bash") == "bash"
    assert get_file_extension("bash") == "sh"
    assert uses_stdin("bash")


def test_shared_sandbox_user_id():
    assert get_user_id_for_language("py") == get_user_id_for_language("bash")
    assert get_user_id_for_language("py") >= 0


def test_sandbox_uid_override(monkeypatch):
    monkeypatch.setenv("SANDBOX_UID", "1234")
    assert languages._get_sandbox_user_id() == 1234
    monkeypatch.setenv("SANDBOX_UID", "-1")
    with pytest.raises(ValueError):
        languages._get_sandbox_user_id()
