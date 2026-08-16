from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from .. import schemas
from ..auth import get_current_user
from ..config import get_settings
from ..database import get_db
from ..models import User
from ..sql_guard import UnsafeQueryError, validate_select_sql

router = APIRouter(prefix="/query", tags=["query"])
settings = get_settings()

SCHEMA_DESCRIPTION = """\
Table: payments
Columns:
  id             TEXT (uuid, primary key)
  user_id        TEXT (uuid, foreign key -> users.id)
  amount         REAL (dollars, e.g. 42.50)
  currency       TEXT (e.g. 'usd')
  status         TEXT (e.g. 'succeeded', 'failed', 'pending')
  description    TEXT (invoice description, may be null)
  customer_name  TEXT (may be null)
  source         TEXT ('seed' | 'demo' | 'stripe_webhook')
  created_at     TIMESTAMP
"""

SYSTEM_PROMPT = f"""You translate a plain-English question into a single \
read-only SQLite SELECT statement against this schema:

{SCHEMA_DESCRIPTION}

Strict rules:
- Output ONLY the raw SQL. No markdown code fences, no explanation, no \
trailing semicolon.
- Exactly one SELECT statement. Never use INSERT/UPDATE/DELETE/DROP/ALTER \
or any other statement type.
- Only ever select from the `payments` table. Never reference any other \
table.
- ALWAYS include `WHERE user_id = :user_id` (or add \
`AND user_id = :user_id` if you already have a WHERE clause) - this is a \
literal bind-parameter placeholder, not a value to fill in.
- Prefer aggregate functions (SUM, COUNT, AVG) when the question asks for a \
total, count, or average rather than returning raw rows.
"""


def _get_anthropic_client():
    if not settings.anthropic_api_key:
        raise HTTPException(
            status_code=501,
            detail="AI query feature is not configured (missing ANTHROPIC_API_KEY)",
        )
    import anthropic

    return anthropic.Anthropic(api_key=settings.anthropic_api_key)


def _strip_code_fence(text_: str) -> str:
    t = text_.strip()
    if t.startswith("```"):
        lines = t.split("\n")
        lines = lines[1:]
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        t = "\n".join(lines).strip()
    return t


@router.post("/ask", response_model=schemas.AskResponse)
def ask(
    payload: schemas.AskRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    client = _get_anthropic_client()

    response = client.messages.create(
        model=settings.anthropic_model,
        max_tokens=300,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": payload.question}],
    )
    raw_sql = "".join(block.text for block in response.content if block.type == "text")
    raw_sql = _strip_code_fence(raw_sql)

    try:
        safe_sql = validate_select_sql(raw_sql)
    except UnsafeQueryError as e:
        raise HTTPException(status_code=422, detail=f"Could not run a safe query for that question: {e}")

    try:
        result = db.execute(text(safe_sql), {"user_id": current_user.id})
        columns = list(result.keys())
        rows = [list(r) for r in result.fetchall()]
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Query failed: {e}")

    # Make sure everything is JSON-serializable (e.g. datetimes).
    rows = [[str(v) if not isinstance(v, (int, float, str, type(None))) else v for v in row] for row in rows]

    return schemas.AskResponse(
        question=payload.question,
        sql=safe_sql,
        columns=columns,
        rows=rows,
        row_count=len(rows),
    )
