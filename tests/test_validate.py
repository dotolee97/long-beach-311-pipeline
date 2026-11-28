from validate import CHECKS


def test_every_check_has_a_valid_severity():
    for name, severity, sql in CHECKS:
        assert severity in ("error", "warn"), name