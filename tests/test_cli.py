import json

from helpers import SAMPLE
from rules_archaeologist import llm
from rules_archaeologist.cli import main
from rules_archaeologist.engine import dig


def test_demo_runs(capsys):
    assert main(["demo", "--no-color", "--limit", "3"]) == 0
    assert "undocumented business rules" in capsys.readouterr().out


def test_out_dir(tmp_path):
    assert main(["dig", str(SAMPLE), "--out-dir", str(tmp_path), "-q"]) == 0
    for name in ("report.html", "catalogue.md", "rules.json", "rules.csv", "card.svg", "badge.md", "dig.txt"):
        assert (tmp_path / name).stat().st_size > 0


def test_gate_exit_code():
    assert main(["dig", str(SAMPLE), "-q", "--max-undocumented", "5"]) == 1
    assert main(["dig", str(SAMPLE), "-q", "--max-undocumented", "9999"]) == 0


def test_bad_path_exit_2(capsys):
    assert main(["dig", "/no/such/dir"]) == 2


def test_json_to_file(tmp_path):
    out = tmp_path / "r.json"
    assert main(["dig", str(SAMPLE), "-f", "json", "-o", str(out)]) == 0
    assert json.loads(out.read_text())["site"] == "legacy-bank"


def test_detectors_command(capsys):
    assert main(["detectors"]) == 0
    assert "level-88" in capsys.readouterr().out


def test_dry_run_sends_nothing(capsys, monkeypatch):
    monkeypatch.setattr(llm, "_http_post", lambda *a: (_ for _ in ()).throw(AssertionError("network")))
    assert main(["demo", "--llm-dry-run"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["rules"][0].keys() == {"id", "sentence", "code"}


def test_llm_rewrite_validated(monkeypatch):
    d = dig(SAMPLE)
    good, bad = d.rules[0], d.rules[1]
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")

    def transport(url, headers, body):
        assert url.startswith("https://")
        reply = {"rules": [{"id": good.rid, "text": "Rewritten: " + good.sentence},
                           {"id": bad.rid, "text": "No numbers here"}]}
        return {"content": [{"type": "text", "text": json.dumps(reply)}]}

    note = llm.rewrite(d, "anthropic", transport=transport)
    assert good.text.startswith("Rewritten") and bad.rewritten == "" and "1 sentences rewritten" in note


def test_llm_refuses_plain_http():
    try:
        llm._check_url("http://example.com/v1")
    except llm.LLMError:
        return
    raise AssertionError("expected refusal")


def test_llm_needs_a_key(monkeypatch):
    for k in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "OLLAMA_HOST"):
        monkeypatch.delenv(k, raising=False)
    assert llm.detect_provider() is None
