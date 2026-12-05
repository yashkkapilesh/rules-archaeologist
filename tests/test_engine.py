from helpers import SAMPLE, dig_text, sentences
from rules_archaeologist.engine import DigError, dig
from rules_archaeologist.langs import detect, split_lines

COBOL = """\
       IDENTIFICATION DIVISION.
       PROGRAM-ID. T1.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  REC.
           05  ACCT-STATUS   PIC X.
               88  ACCT-CLOSED VALUE 'C'.
           05  WS-EOF        PIC X VALUE 'N'.
       PROCEDURE DIVISION.
       1000-MAIN.
      * MINIMUM BALANCE 500 EARNS NO INTEREST
           IF ACCT-BAL < 500
              MOVE 0 TO WS-INT-RATE
           END-IF
           IF WS-EOF = 'Y'
              STOP RUN
           END-IF
           IF ACCT-CLOSED
              PERFORM 9000-SKIP
           END-IF.
"""


def test_sample_is_deterministic():
    a, b = dig(SAMPLE), dig(SAMPLE)
    assert [(r.rid, r.sentence, r.confidence) for r in a.rules] == [(r.rid, r.sentence, r.confidence) for r in b.rules]
    assert len(a.rules) >= 50 and len(a.undocumented) < len(a.rules)


def test_sample_strata_order_oldest_at_bottom():
    d = dig(SAMPLE)
    assert d.strata[-1].lang == "cobol" and d.strata[0].lang == "csharp"
    assert [s.no for s in d.strata] == list(range(1, len(d.strata) + 1))


def test_numbering_and_grid():
    d = dig(SAMPLE)
    assert [r.num for r in d.rules] == list(range(1, len(d.rules) + 1))
    assert all(r.grid[0] in "ABCDEFGHIJKL" and r.grid[1:] == str(r.stratum_no) for r in d.rules)


def test_cobol_threshold_and_comment_documents(tmp_path):
    d = dig_text(tmp_path, "T1.cbl", COBOL)
    r = next(r for r in d.rules if "500" in r.sentence)
    assert r.sentence == "When account balance is below 500, set interest rate to 0."
    assert r.documented and r.documented_by == "comment at line 11"


def test_cobol_eof_flag_is_not_a_rule(tmp_path):
    d = dig_text(tmp_path, "T1.cbl", COBOL)
    assert not any("eof" in s.lower() for s in sentences(d))


def test_cobol_88_definition_and_use(tmp_path):
    d = dig_text(tmp_path, "T1.cbl", COBOL)
    s = sentences(d)
    assert "Account status “C” means closed." in s
    assert any(x.startswith("When account status is “C” (closed), run skip") for x in s)


def test_plsql_validation_merges_message(tmp_path):
    d = dig_text(tmp_path, "p.pkb", """CREATE OR REPLACE PACKAGE BODY p AS
  PROCEDURE x(p_amount NUMBER) IS BEGIN
    IF p_amount > 10000 THEN
      raise_application_error(-20001, 'Limit exceeded');
    END IF;
  END x;
END p;
""")
    v = [r for r in d.rules if r.kind == "validation"]
    assert len(v) == 1 and v[0].message == "Limit exceeded" and "10,000" in v[0].sentence


def test_plsql_case_lookup(tmp_path):
    d = dig_text(tmp_path, "p.pkb", """CREATE OR REPLACE FUNCTION f(p_tier VARCHAR2) RETURN NUMBER IS
  v_discount NUMBER;
BEGIN
  v_discount := CASE p_tier WHEN 'GOLD' THEN 0.1 WHEN 'SILVER' THEN 0.05 ELSE 0 END;
  RETURN v_discount;
END;
""")
    r = next(r for r in d.rules if r.kind == "lookup")
    assert ("“GOLD”", "0.1") in r.entries and "discount" in r.sentence


def test_sql_check_constraint(tmp_path):
    d = dig_text(tmp_path, "s.sql", "CREATE TABLE loans (\n  term NUMBER CHECK (term_months BETWEEN 12 AND 360)\n);\n")
    r = d.rules[0]
    assert r.kind == "constraint" and "between 12 and 360" in r.sentence and r.confidence >= 0.75


def test_java_if_throw_and_switch(tmp_path):
    d = dig_text(tmp_path, "A.java", """class A {
  void v(int age) {
    if (age < 18) { throw new IllegalArgumentException("Too young"); }
    for (int i = 0; i < 10; i++) { if (i > 3) { continue; } }
  }
  String band(String tier) {
    switch (tier) { case "G": return "Gold"; case "S": return "Silver"; default: return "None"; }
  }
}
""")
    kinds = sorted(r.kind for r in d.rules)
    assert kinds == ["lookup", "validation"]


def test_python_if_and_constant(tmp_path):
    d = dig_text(tmp_path, "m.py", "LATE_FEE_RATE = 0.05\n\ndef f(days_late, fee):\n    if days_late > 30:\n        fee = 25\n    return fee\n")
    s = sentences(d)
    assert "Late fee rate is fixed at 0.05 (5%)." in s
    assert "When days late is more than 30, set fee to 25." in s


def test_javascript_object_lookup(tmp_path):
    d = dig_text(tmp_path, "r.js", "const shippingRates = { 'US': 5, 'CA': 9, 'EU': 12 };\n")
    assert d.rules[0].kind == "lookup" and len(d.rules[0].entries) == 3


def test_docs_folder_marks_documented(tmp_path):
    (tmp_path / "README.md").write_text("Amounts over 10,000 per day are rejected.\n")
    d = dig_text(tmp_path, "t.py", "def t(amount):\n    if amount > 10000:\n        raise ValueError('too much')\n")
    assert d.rules[0].documented_by == "README.md"


def test_min_confidence_filter():
    full = dig(SAMPLE)
    high = dig(SAMPLE, min_level="high")
    assert 0 < len(high.rules) < len(full.rules) and all(r.level == "high" for r in high.rules)


def test_exclude():
    d = dig(SAMPLE, exclude=["cobol/"])
    assert not any(f.lang == "cobol" for f in d.files)


def test_missing_path_raises():
    try:
        dig("/nonexistent/path/xyz")
    except DigError:
        return
    raise AssertionError("expected DigError")


def test_empty_folder(tmp_path):
    d = dig(tmp_path)
    assert d.rules == [] and d.strata == []


def test_binary_and_hidden_skipped(tmp_path):
    (tmp_path / "x.py").write_bytes(b"\x00\x01binary")
    (tmp_path / ".hidden.py").write_text("if amount > 5:\n    x = 1\n")
    d = dig(tmp_path)
    assert d.files == []


def test_language_detection():
    assert detect("A.CBL", "") == "cobol"
    assert detect("x.sql", "CREATE OR REPLACE PACKAGE BODY p AS") == "plsql"
    assert detect("x.sql", "CREATE TABLE t (a int);") == "sql"
    assert detect("x.txt", "") is None


def test_comment_split_keeps_strings():
    lines = split_lines("x := '--not a comment'; -- real comment\n", "plsql")
    assert "--not a comment" in lines[0].code and lines[0].comment == "real comment"
