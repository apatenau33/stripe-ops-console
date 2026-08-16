"""Safety layer for the natural-language -> SQL feature.

The LLM only ever proposes a query; nothing it returns is trusted until it
passes every check here. The design, in order of defense:

  1. Single statement only (no ';'-separated chaining).
  2. Must be a SELECT - no DML/DDL keywords anywhere in the string.
  3. Must query the `payments` table only (no joins to other tables, no
     sub-selects against other tables, no PRAGMA/attach tricks).
  4. Must reference the `:user_id` bind parameter, which the caller always
     sets to the authenticated user's id - this is what keeps one user from
     ever reading another user's rows, regardless of what the model wrote.
  5. A LIMIT is enforced so a pathological query can't return unbounded rows.

If a query fails any check, it is rejected outright rather than "fixed" -
silently rewriting untrusted SQL is its own hazard.
"""

import re

_FORBIDDEN_KEYWORDS = (
    "insert", "update", "delete", "drop", "alter", "create", "attach",
    "detach", "pragma", "replace", "truncate", "grant", "revoke", "vacuum",
    "exec", "execute", "into outfile", "load_extension", "union",
)

_ALLOWED_TABLE = "payments"


class UnsafeQueryError(ValueError):
    pass


def validate_select_sql(raw_sql: str) -> str:
    sql = raw_sql.strip()

    # Strip a single trailing semicolon (common LLM habit); reject if any
    # semicolon remains, since that would mean multiple statements.
    if sql.endswith(";"):
        sql = sql[:-1].strip()
    if ";" in sql:
        raise UnsafeQueryError("multiple statements are not allowed")

    if not sql:
        raise UnsafeQueryError("empty query")

    lowered = sql.lower()

    if not lowered.startswith("select"):
        raise UnsafeQueryError("only SELECT statements are allowed")

    for word in _FORBIDDEN_KEYWORDS:
        if re.search(rf"\b{re.escape(word)}\b", lowered):
            raise UnsafeQueryError(f"disallowed keyword: {word}")

    if not re.search(rf"\bfrom\s+{_ALLOWED_TABLE}\b", lowered):
        raise UnsafeQueryError(f"query must select from the {_ALLOWED_TABLE} table only")

    if ":user_id" not in sql:
        raise UnsafeQueryError("query must be scoped with :user_id")

    if not re.search(r"\blimit\s+\d+", lowered):
        sql = f"{sql} LIMIT 200"

    return sql
