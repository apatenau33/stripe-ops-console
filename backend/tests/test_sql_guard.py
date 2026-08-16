import pytest

from app.sql_guard import UnsafeQueryError, validate_select_sql


def test_accepts_simple_scoped_select():
    sql = "SELECT * FROM payments WHERE user_id = :user_id"
    out = validate_select_sql(sql)
    assert out.startswith("SELECT")
    assert "LIMIT 200" in out


def test_accepts_aggregate_query():
    sql = "SELECT SUM(amount) FROM payments WHERE user_id = :user_id AND status = 'succeeded'"
    out = validate_select_sql(sql)
    assert "SUM(amount)" in out


def test_preserves_existing_limit():
    sql = "SELECT * FROM payments WHERE user_id = :user_id LIMIT 10"
    out = validate_select_sql(sql)
    assert out.count("LIMIT") == 1
    assert "LIMIT 10" in out


@pytest.mark.parametrize(
    "sql",
    [
        "DROP TABLE payments",
        "DELETE FROM payments WHERE user_id = :user_id",
        "UPDATE payments SET amount = 0 WHERE user_id = :user_id",
        "INSERT INTO payments (amount) VALUES (1)",
        "SELECT * FROM users WHERE user_id = :user_id",
        "SELECT * FROM payments; DROP TABLE payments; -- :user_id",
        "SELECT * FROM payments",  # missing :user_id scoping
        "PRAGMA table_info(payments)",
        "SELECT * FROM payments WHERE user_id = :user_id UNION SELECT * FROM users",
    ],
)
def test_rejects_unsafe_queries(sql):
    with pytest.raises(UnsafeQueryError):
        validate_select_sql(sql)
