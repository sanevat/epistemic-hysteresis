from epistemic_hysteresis.formal.language import (
    And,
    Bel,
    Fact,
    Not,
    Variable,
    believes,
    boolean,
    enumerate_paths,
    normalize_path,
    parse,
)


def test_normalize_collapses_consecutive_duplicates():
    assert normalize_path(("A", "A", "B", "B", "A")) == ("A", "B", "A")
    assert normalize_path(()) == ()
    assert normalize_path(("A",)) == ("A",)


def test_enumerate_paths_two_agents_alternate():
    paths = enumerate_paths(("A", "B"), 3)
    assert () in paths
    assert ("A",) in paths and ("B",) in paths
    assert ("A", "B") in paths and ("B", "A") in paths
    assert ("A", "B", "A") in paths and ("B", "A", "B") in paths
    # no path contains consecutive duplicates
    for p in paths:
        for i in range(len(p) - 1):
            assert p[i] != p[i + 1]
    # counts: 1 (empty) + 2 + 2 + 2
    assert len(paths) == 1 + 2 + 2 + 2


def test_variable_validation():
    v = Variable("loc", ("RED", "BLUE"))
    v.check_value("RED")
    try:
        Variable("bad", ("ONLY",))
        assert False, "should require >=2 values"
    except ValueError:
        pass


def test_builder_and_depth():
    f = believes(["A", "B"], "loc", "BLUE")
    assert isinstance(f, Bel) and isinstance(f.inner, Bel)
    assert f.depth() == 2
    assert boolean("rain").domain == ("TRUE", "FALSE")


def test_parse_roundtrip_like():
    assert parse("loc=BLUE") == Fact("loc", "BLUE")
    assert parse("B_A[loc=RED]") == Bel("A", Fact("loc", "RED"))
    assert parse("B_A[B_B[loc=BLUE]]") == Bel("A", Bel("B", Fact("loc", "BLUE")))
    assert parse("~loc=BLUE") == Not(Fact("loc", "BLUE"))
    f = parse("B_A[loc=BLUE] & B_B[loc=RED]")
    assert isinstance(f, And)
