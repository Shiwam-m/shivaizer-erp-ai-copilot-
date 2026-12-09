"""Server-side MySQL database-per-tenant router using read-only tenant pools."""

from typing import Any, Dict, List, Tuple
import mysql.connector
from mysql.connector import pooling

from app.config import get_settings


class TenantDatabaseRouter:
    """Routes queries to the authenticated tenant's dedicated read-only MySQL pool."""

    def __init__(self) -> None:
        self._pools: Dict[str, pooling.MySQLConnectionPool] = {}

    def get_tenant_db_info(self, tenant_id: str) -> Tuple[str, str, str]:
        registry = get_settings().tenant_db_registry()
        if tenant_id not in registry:
            raise ValueError(f"Unknown or inactive tenant '{tenant_id}'.")
        return registry[tenant_id]

    def _get_pool(self, tenant_id: str) -> pooling.MySQLConnectionPool:
        if tenant_id not in self._pools:
            settings = get_settings()
            db_name, db_user, db_pass = self.get_tenant_db_info(tenant_id)
            self._pools[tenant_id] = pooling.MySQLConnectionPool(
                pool_name=f"pool_{tenant_id}",
                pool_size=5,
                host=settings.mysql_host,
                port=settings.mysql_port,
                database=db_name,
                user=db_user,
                password=db_pass,
                autocommit=True,
            )
        return self._pools[tenant_id]

    def execute_read_only(
        self,
        tenant_id: str,
        sql: str,
        params: Tuple[Any, ...] = (),
    ) -> List[Dict[str, Any]]:
        """Execute a read-only query strictly inside the caller's tenant DB pool."""
        pool = self._get_pool(tenant_id)
        conn = pool.get_connection()
        try:
            cursor = conn.cursor(dictionary=True)
            try:
                cursor.execute(sql, params)
                rows = cursor.fetchall()
                return [dict(r) for r in rows]
            finally:
                cursor.close()
        finally:
            conn.close()


db_router = TenantDatabaseRouter()
