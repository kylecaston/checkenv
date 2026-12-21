import json
import os
import subprocess
import sys
from unittest.mock import patch

import pytest
from jsonschema.exceptions import ValidationError

from checkenv import CheckEnv, EnvCheckResultRow, EnvCheckResults, _handle_exit, check
from checkenv.exceptions import CheckEnvException

dir_path = os.path.dirname(os.path.realpath(__file__))


@pytest.fixture
def init_env(monkeypatch, tmp_path):
    # Isolate the default env.json path and restore defaults written by checkenv.
    monkeypatch.chdir(tmp_path)
    with patch.dict(os.environ, clear=True):
        yield


def test_import_preserves_standard_streams():
    subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys; out, err = sys.stdout, sys.stderr; import checkenv; "
            "assert sys.stdout is out and sys.stderr is err",
        ],
        capture_output=True,
        check=True,
    )


def test_redirected_output_is_plain_text(init_env, capsys):
    check(filename=os.path.join(dir_path, "fixtures/valid_no_mandatory.json"))
    output = capsys.readouterr().out
    assert "OPTIONAL_1" in output
    assert "\x1b[" not in output


@pytest.mark.parametrize(
    ("contents", "error"),
    [(b'{"PORT":}', json.JSONDecodeError), (b"\xff", UnicodeDecodeError)],
)
def test_invalid_json_file(tmp_path, capsys, contents, error):
    config = tmp_path / "env.json"
    config.write_bytes(contents)
    with pytest.raises(SystemExit) as exc:
        check(str(config))
    assert exc.value.code == 1
    assert "env.json" in capsys.readouterr().out

    with pytest.raises(error):
        check(str(config), raise_exception=True, no_output=True)
    assert capsys.readouterr() == ("", "")


def test_main_import_different_filename_doesnt_exist_sys_exit(init_env):
    with pytest.raises(SystemExit) as exc:
        check()
    assert exc.type is SystemExit
    assert exc.value.code == 1


def test_main_import_different_filename_doesnt_exist_raise_error(init_env):
    with pytest.raises(OSError):
        check(raise_exception=True)


def test_main_import_invalid_json_sys_exit(init_env):
    with pytest.raises(SystemExit) as exc:
        check(filename=os.path.join(dir_path, "fixtures/invalid.json"))
    assert exc.type is SystemExit
    assert exc.value.code == 1


def test_main_import_invalid_json_raise_exception(init_env):
    with pytest.raises(ValidationError) as exc:
        check(filename=os.path.join(dir_path, "fixtures/invalid.json"), raise_exception=True)
    assert exc.type is ValidationError


def test_main_import_invalid_json_raise_exception_no_output(init_env, capsys):
    with pytest.raises(ValidationError) as exc:
        check(
            filename=os.path.join(dir_path, "fixtures/invalid.json"),
            raise_exception=True,
            no_output=True,
        )
    assert exc.type is ValidationError
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == ""


def test_main_import_invalid_json_raise_exception_with_output(init_env, capsys):
    with pytest.raises(ValidationError) as exc:
        check(
            filename=os.path.join(dir_path, "fixtures/invalid.json"),
            raise_exception=True,
            no_output=False,
        )
    assert exc.type is ValidationError
    captured = capsys.readouterr()
    assert captured.out != ""  # should be some error message output
    assert captured.err == ""  # nothing gets sent to stderr


def test_main_import_valid_json_checkenv_succeeds_and_continues(init_env):
    check(filename=os.path.join(dir_path, "fixtures/valid_no_mandatory.json"))


def test_main_import_valid_json_checkenv_fails_and_exits(init_env):
    with pytest.raises(SystemExit) as exc:
        check(filename=os.path.join(dir_path, "fixtures/valid1.json"))
    assert exc.type is SystemExit
    assert exc.value.code == 1


def test_main_import_raise_exception_on_error(init_env):
    with pytest.raises(CheckEnvException) as exc:
        check(filename=os.path.join(dir_path, "fixtures/valid2.json"), raise_exception=True)
    assert exc.type is CheckEnvException


def test_main_import_raise_exception_on_error_details(init_env):
    with pytest.raises(CheckEnvException) as exc:
        check(filename=os.path.join(dir_path, "fixtures/valid2.json"), raise_exception=True)
    assert exc.value.missing == ["VALUE1_NOT_SET"]
    assert set(exc.value.optional) == {"VALUE3_NOT_SET_NOT_REQUIRED", "VALUE2_NOT_SET_WITH_DEFAULT"}


def test_main_import_valid_json_checkenv_succeeds_and_continues_no_output(init_env, capsys):
    check(filename=os.path.join(dir_path, "fixtures/valid_no_mandatory.json"), no_output=True)
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == ""


def test_no_config_file(init_env):
    with pytest.raises(OSError):
        instance = CheckEnv()
        instance.load_spec_file()


def test_invalid_config(init_env):
    with pytest.raises(ValidationError):
        instance = CheckEnv(env_filename=os.path.join(dir_path, "fixtures/invalid.json"))
        instance.load_spec_file()


def test_valid_config_loads():
    instance = CheckEnv(env_filename=os.path.join(dir_path, "fixtures/valid1.json"))
    instance.load_spec_file()


def test_apply_spec_before_load_raises_runtime_error():
    instance = CheckEnv()

    with pytest.raises(RuntimeError, match="Cannot apply checkenv spec before loading"):
        instance.apply_spec()


def test_print_before_load_raises_runtime_error():
    with pytest.raises(RuntimeError, match="before loading"):
        CheckEnv().print_results(["PORT"], EnvCheckResults.MISSING)


def test_reapply_checks_current_environment(init_env):
    instance = CheckEnv(os.path.join(dir_path, "fixtures/valid2.json"))
    instance.load_spec_file()
    instance.apply_spec()
    instance.apply_spec()
    assert instance.missing == ["VALUE1_NOT_SET"]
    assert instance.optional == ["VALUE3_NOT_SET_NOT_REQUIRED"]

    os.environ.update(VALUE1_NOT_SET="provided", VALUE3_NOT_SET_NOT_REQUIRED="provided")
    instance.apply_spec()
    assert not instance.check_failed
    assert instance.optional == []


def test_failed_reload_discards_previous_spec(init_env, tmp_path):
    config = tmp_path / "env.json"
    config.write_text('{"PORT": true}')
    instance = CheckEnv(str(config))
    instance.load_spec_file()
    instance.apply_spec()
    config.write_text("{")
    with pytest.raises(json.JSONDecodeError):
        instance.load_spec_file()
    assert instance.missing == []
    with pytest.raises(RuntimeError, match="before loading"):
        instance.apply_spec()


def test_all_env_names_set_valid1(init_env):
    os.environ.update({f"VALUE{i}": f"value{i}" for i in range(1, 6)})

    instance = CheckEnv(env_filename=os.path.join(dir_path, "fixtures/valid1.json"))
    instance.load_spec_file()
    instance.apply_spec()

    # nothing should be in mandatory or optional sets
    assert instance.missing == []
    assert instance.optional == []
    assert not instance.check_failed


def test_mandatory_value_not_set_valid2(init_env):
    instance = CheckEnv(env_filename=os.path.join(dir_path, "fixtures/valid2.json"))
    instance.load_spec_file()
    instance.apply_spec()
    assert instance.missing == ["VALUE1_NOT_SET"]
    assert {"VALUE3_NOT_SET_NOT_REQUIRED", "VALUE2_NOT_SET_WITH_DEFAULT"} == set(instance.optional)


def test_default_mandatory_value_set(init_env):
    instance = CheckEnv(env_filename=os.path.join(dir_path, "fixtures/valid2.json"))
    instance.load_spec_file()
    instance.apply_spec()
    assert os.getenv("VALUE2_NOT_SET_WITH_DEFAULT") == "3000"


def test_ensure_check_failed(init_env):
    instance = CheckEnv(env_filename=os.path.join(dir_path, "fixtures/valid2.json"))
    instance.load_spec_file()
    instance.apply_spec()
    assert instance.check_failed


def test_empty_environment_variable_counts_as_set(init_env, tmp_path):
    env_file = tmp_path / "env.json"
    env_file.write_text(json.dumps({"VALUE_EMPTY": True}))
    os.environ["VALUE_EMPTY"] = ""

    instance = CheckEnv(env_filename=str(env_file))
    instance.load_spec_file()
    instance.apply_spec()

    assert instance.missing == []
    assert instance.optional == []


def test_false_default_value_is_applied(init_env, tmp_path):
    env_file = tmp_path / "env.json"
    env_file.write_text(json.dumps({"VALUE_FALSE_DEFAULT": {"default": False}}))

    instance = CheckEnv(env_filename=str(env_file))
    instance.load_spec_file()
    instance.apply_spec()

    assert os.getenv("VALUE_FALSE_DEFAULT") == "False"
    assert instance.optional == ["VALUE_FALSE_DEFAULT"]


def test_zero_default_value_is_applied(init_env, tmp_path):
    env_file = tmp_path / "env.json"
    env_file.write_text(json.dumps({"VALUE_ZERO_DEFAULT": {"default": 0}}))

    instance = CheckEnv(env_filename=str(env_file))
    instance.load_spec_file()
    instance.apply_spec()

    assert os.getenv("VALUE_ZERO_DEFAULT") == "0"
    assert instance.optional == ["VALUE_ZERO_DEFAULT"]


def test_unknown_object_property_is_invalid(init_env, tmp_path):
    env_file = tmp_path / "env.json"
    env_file.write_text(json.dumps({"VALUE_1": {"requried": False}}))

    instance = CheckEnv(env_filename=str(env_file))
    with pytest.raises(ValidationError):
        instance.load_spec_file()


def test_plural_string_length_zero():
    default = EnvCheckResults(None, None, None)
    result = default._plural_string(0)
    assert result == "s are"


def test_plural_string_length_one():
    default = EnvCheckResults(None, None, None)
    result = default._plural_string(1)
    assert result == " is"


def test_plural_string_length_two():
    default = EnvCheckResults(None, None, None)
    result = default._plural_string(2)
    assert result == "s are"


def test_envcheckresults_repr():
    results = EnvCheckResults(
        ["VALUE_1", "VALUE_2"],
        {
            "VALUE_1": True,
            "VALUE_2": {
                "default": "default-value",
                "description": "example description",
            },
        },
        EnvCheckResults.MISSING,
    )

    assert str(results) == (
        "The following 2 environment variables are required\n"
        "VALUE_1\n"
        "VALUE_2 (default=default-value) example description"
    )


def test_envcheckresultrow_constructor():
    env_name = "FIELD_1"
    default = "DEFAULT_1"
    description = "DESCRIPTION_1"
    instance = EnvCheckResultRow(env_name, default=default, description=description)
    assert instance.name == env_name
    assert instance.default == default
    assert instance.description == description


def test_envcheckresultrow_repr_no_default_no_desc():
    env_name = "FIELD_1"
    instance = EnvCheckResultRow(env_name)
    assert str(instance) == env_name


def test_envcheckresultrow_repr_default_no_desc():
    env_name = "FIELD_1"
    default = "DEFAULT_1"
    instance = EnvCheckResultRow(env_name, default=default)
    assert str(instance) == "FIELD_1 (default=DEFAULT_1)"


def test_envcheckresultrow_repr_no_default_desc():
    env_name = "FIELD_1"
    description = "DESCRIPTION_1"
    instance = EnvCheckResultRow(env_name, description=description)
    assert str(instance) == "FIELD_1 DESCRIPTION_1"


def test_envcheckresultrow_repr_default_desc():
    env_name = "FIELD_1"
    default = "DEFAULT_1"
    description = "DESCRIPTION_1"
    instance = EnvCheckResultRow(env_name, default=default, description=description)
    assert str(instance) == "FIELD_1 (default=DEFAULT_1) DESCRIPTION_1"


def test_handle_exit_raise_exception_without_exception():
    with pytest.raises(RuntimeError, match="checkenv exited without an exception"):
        _handle_exit(raise_exc=True)
