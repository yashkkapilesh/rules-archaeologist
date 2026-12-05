from rules_archaeologist import conditions as C
from rules_archaeologist import humanize as H


def test_words_cobol_identifier():
    assert H.words("WS-ACCT-BAL") == ["account", "balance"]


def test_words_plsql_and_camel():
    assert H.words("p_credit_score") == ["credit", "score"]
    assert H.words("annualIncome") == ["annual", "income"]


def test_words_method_calls():
    assert H.phrase("applicant.getCountry()") == "country"
    assert H.phrase("documents.size()") == "number of documents"


def test_paragraph_number_prefix_dropped():
    assert H.phrase("1000-READ-ACCOUNT") == "read account"


def test_number_grouping():
    assert H.number("100000") == "100,000"
    assert H.number("2500") == "2,500"
    assert H.number("1998") == "1998"
    assert H.number("0.0125") == "0.0125"


def test_percent():
    assert H.percent("0.0125") == "1.25%"
    assert H.percent("12") == ""


def test_literal_strings():
    assert H.literal("'GOLD'") == "“GOLD”"
    assert H.is_literal("'A'") and H.is_literal("5000") and not H.is_literal("WS-BAL")


def test_technical_names():
    assert H.is_technical("i") and H.is_technical("WS-EOF") and H.is_technical("WS-FILE-STATUS")
    assert not H.is_technical("ACCT-BAL")


def test_domain():
    assert H.domain_of(["interest", "rate"]) == "Interest and rates"
    assert H.domain_of(["foo"]) == "Other"


def test_expression_keeps_quoted_text():
    assert "“1099-INT”" in H.expression("{'form': '1099-INT'}")
    assert H.expression("ACCT-BAL * WS-INT-RATE / 12") == "account balance × interest rate ÷ 12"


def test_cobol_wordy_operators():
    parts = C.parse("ACCT-BAL IS GREATER THAN OR EQUAL TO 500", "cobol")
    assert parts[0][1].op == ">=" and parts[0][1].values == ["500"]
    parts = C.parse("CUST-AGE NOT LESS THAN 65", "cobol")
    assert parts[0][1].op == ">="


def test_between_and_in():
    p = C.parse("term_months BETWEEN 12 AND 360", "sql")
    assert p[0][1].op == "between" and p[0][1].values == ["12", "360"]
    p = C.parse("status IN ('A', 'D')", "sql")
    assert p[0][1].op == "in" and p[0][1].values == ["'A'", "'D'"]


def test_literal_on_left_is_swapped():
    p = C.parse("5000 < amount", "java")
    assert p[0][1].subject == "amount" and p[0][1].op == ">"


def test_java_equals():
    p = C.parse('!country.equals("US")', "java")
    assert p[0][1].negated and p[0][1].values == ['"US"']


def test_action_variants():
    assert C.action("MOVE 12.00 TO WS-MAINT-FEE", "cobol").text == "set maintenance fee to 12.00"
    assert C.action("v_decision := 'REFER';", "plsql").text == "set decision to “REFER”"
    a = C.action("raise_application_error(-20010, 'Too low')", "plsql")
    assert a.reject and a.message == "Too low"
    assert C.action('throw new X("Nope")', "java").reject
