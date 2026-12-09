"""AST-based MySQL query safety & RBAC validator using sqlglot."""

import re
from typing import Set, Tuple

import sqlglot
from sqlglot import exp

from app.models import RoleType
from app.security.rbac import ALLOWED_TABLES, BLOCKED_COLUMNS


FORBIDDEN_SCHEMAS = frozenset(
    {
        "information_schema",
        "mysql",
        "performance_schema",
        "sys",
        "shivaizer_control",
    }
)

FORBIDDEN_FUNCTIONS = frozenset(
    {
        "sleep",
        "benchmark",
        "load_file",
        "user",
        "current_user",
        "session_user",
        "system_user",
        "database",
        "schema",
        "version",
    }
)

MAX_ROW_LIMIT = 200


class SqlValidationError(ValueError):
    """Raised when generated or requested SQL violates safety or RBAC policies."""


def validate_and_rewrite_sql(
    sql: str,
    role: RoleType,
    allowed_tenant_db: str,
) -> str:
    """Validate SQL AST against read-only, tenant-isolation, and RBAC rules."""
    cleaned = sql.strip().rstrip(";").strip()
    if not cleaned:
        raise SqlValidationError("Empty SQL statement is not allowed.")

    if re.search(r"\binto\s+(outfile|dumpfile)\b", cleaned, re.IGNORECASE):
        raise SqlValidationError("SQL file export clauses (INTO OUTFILE/DUMPFILE) are forbidden.")

    try:
        parsed_list = sqlglot.parse(cleaned, read="mysql")
    except Exception as exc:
        raise SqlValidationError(f"Invalid MySQL syntax: {exc}") from exc

    if len(parsed_list) != 1 or parsed_list[0] is None:
        raise SqlValidationError("Only a single SQL statement is permitted.")

    tree = parsed_list[0]
    if not isinstance(tree, exp.Select):
        raise SqlValidationError(
            f"Only read-only SELECT queries are permitted (got {type(tree).__name__})."
        )

    if tree.find(exp.Union, exp.Intersect, exp.Except):
        raise SqlValidationError("Set operations (UNION/INTERSECT/EXCEPT) are blocked.")

    cte_names: Set[str] = {
        cte.alias_or_name.lower()
        for cte in tree.find_all(exp.CTE)
        if cte.alias_or_name
    }

    allowed_tables = ALLOWED_TABLES[role]
    for table in tree.find_all(exp.Table):
        schema_name = (table.db or "").lower()
        table_name = (table.name or "").lower()

        if schema_name:
            if schema_name in FORBIDDEN_SCHEMAS:
                raise SqlValidationError(
                    f"Access to system/control schema '{schema_name}' is forbidden."
                )
            if schema_name != allowed_tenant_db.lower():
                raise SqlValidationError(
                    f"Cross-tenant schema access denied: '{schema_name}' is outside tenant DB '{allowed_tenant_db}'."
                )

        if table_name not in cte_names and table_name not in allowed_tables:
            raise SqlValidationError(
                f"RBAC Denied: Role '{role}' cannot query table '{table_name}'."
            )

    blocked_cols = BLOCKED_COLUMNS[role]
    if blocked_cols and list(tree.find_all(exp.Star)):
        raise SqlValidationError(
            f"RBAC Denied: 'SELECT *' is disabled for role '{role}' due to restricted columns ({', '.join(sorted(blocked_cols))})."
        )

    for col in tree.find_all(exp.Column):
        col_name = (col.name or "").lower()
        if col_name in blocked_cols:
            raise SqlValidationError(
                f"RBAC Denied: Role '{role}' cannot access restricted column '{col_name}'."
            )

    for fn in tree.find_all(exp.Func):
        fn_name = fn.sql_name().lower() if hasattr(fn, "sql_name") else ""
        if not fn_name and isinstance(fn, exp.Anonymous):
            fn_name = (fn.name or "").lower()
        if fn_name in FORBIDDEN_FUNCTIONS:
            raise SqlValidationError(f"Dangerous SQL function '{fn_name}' is forbidden.")

    for anon in tree.find_all(exp.Anonymous):
        anon_name = (anon.name or "").lower()
        if anon_name in FORBIDDEN_FUNCTIONS:
            raise SqlValidationError(f"Dangerous SQL function '{anon_name}' is forbidden.")

    limit_node = tree.args.get("limit")
    if limit_node is None:
        tree = tree.limit(MAX_ROW_LIMIT)
    else:
        expr = limit_node.expression
        if isinstance(expr, exp.Literal) and expr.is_int:
            val = int(expr.this)
            if val > MAX_ROW_LIMIT:
                tree = tree.limit(MAX_ROW_LIMIT)
        else:
            tree = tree.limit(MAX_ROW_LIMIT)

    return tree.sql(dialect="mysql")
