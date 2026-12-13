"""Exit codes, output formats and file handling."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from ai_text_humanizer.cli import main

SCRIPT = Path(__file__).parent.parent / "skills/ai-text-humanizer/scripts/ai_text_humanizer"


@pytest.fixture
def folder(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("bad.md").write_text("# Title\r\n\r\nWe delve into it.\r\n", newline="")
    Path("good.md").write_text("We explain it.\n")
    return tmp_path


def test_text_output_and_exit_codes(folder, capsys):
    assert main(["bad.md", "good.md"]) == 1
    assert capsys.readouterr().out.splitlines()[:2] == [
        'bad.md:3:4: ai-vocabulary: "delve"',
        "1 finding in 1 of 2 files",
    ]
    assert main(["lint", "good.md"]) == 0
    assert capsys.readouterr().out == "0 findings in 1 file\n"


def test_folders_skip_hidden_and_installed_files(folder, capsys):
    for name in (".git/a.md", "node_modules/a.md", "sub/a.MD", "sub/a.py"):
        Path(name).parent.mkdir(exist_ok=True)
        Path(name).write_text("We delve.")
    main([".", "--format", "json"])
    paths = [Path(file["path"]).as_posix() for file in json.loads(capsys.readouterr().out)["files"]]
    assert paths == ["bad.md", "good.md", "sub/a.MD"]


def test_json_keys(folder, capsys):
    assert main(["bad.md", "--format", "json"]) == 1
    report = json.loads(capsys.readouterr().out)
    assert report["total"] == 1
    assert list(report["files"][0]["findings"][0]) == ["line", "column", "pattern", "match", "fix", "weak"]


def test_github_annotations_are_escaped(folder, capsys):
    Path("a,b.md").write_text("We delve.")
    main(["a,b.md", "--format", "github"])
    assert capsys.readouterr().out.startswith(
        '::warning file=a%2Cb.md,line=1,col=4,title=ai-vocabulary::"delve"'
    )


def test_wrong_input_exits_2(folder, capsys):
    Path("binary.md").write_bytes(b"\xff\xfe\x00")
    Path("empty").mkdir()
    for arguments in (
        ["no.md"],
        ["binary.md"],
        ["empty"],
        ["good.md", "--ignore", "nope"],
        ["diff", "good.md", "no.md"],
    ):
        assert main(arguments) == 2
        assert capsys.readouterr().err.startswith("humanizer-lint: ")
    with pytest.raises(SystemExit) as error:
        main(["diff", "good.md"])
    assert error.value.code == 2


def test_diff_output(folder, capsys):
    Path("old.md").write_text("It saves 40%.")
    Path("new.md").write_text("It saves time.")
    assert main(["diff", "old.md", "new.md"]) == 1
    assert capsys.readouterr().out == "old.md:1: lost number: 40%\n1 lost, 0 added\n"
    assert main(["diff", "old.md", "old.md"]) == 0


def test_patterns_explains_only_what_is_asked(capsys):
    assert main(["patterns", "em-dash"]) == 0
    assert capsys.readouterr().out.count("## ") == 1
    assert main(["patterns", "nope"]) == 2


def test_a_copied_skill_folder_runs_without_install(tmp_path):
    copy = shutil.copytree(SCRIPT, tmp_path / "scripts/tool")
    copy = copy.rename(copy.with_name("ai_text_humanizer"))
    run = subprocess.run(
        [sys.executable, "-S", copy, "-"], input="We delve.", capture_output=True, text=True, timeout=60
    )
    assert run.returncode == 1, run.stderr
    assert 'stdin:1:4: ai-vocabulary: "delve"' in run.stdout
