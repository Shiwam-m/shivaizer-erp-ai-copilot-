package com.shivaizer.copilot.service;

import com.shivaizer.copilot.security.AuthenticatedUser;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.Map;

@Service
public class AuditService {

    private final JdbcTemplate controlJdbc;

    public AuditService(@Qualifier("controlJdbcTemplate") JdbcTemplate controlJdbc) {
        this.controlJdbc = controlJdbc;
    }

    public void logDecision(
            String requestId,
            AuthenticatedUser user,
            String endpoint,
            String prompt,
            String toolUsed,
            String generatedSql,
            String decision,
            String blockReason,
            int rowCount,
            int latencyMs
    ) {
        try {
            controlJdbc.update(
                    """
                    INSERT INTO audit_logs (
                        request_id, user_id, username, tenant_id, role, endpoint,
                        natural_language_prompt, tool_used, generated_sql, decision,
                        block_reason, row_count, latency_ms
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    requestId,
                    user != null ? user.userId() : null,
                    user != null ? user.username() : "anonymous",
                    user != null ? user.tenantId() : "unknown",
                    user != null ? user.role() : "NONE",
                    endpoint,
                    prompt,
                    toolUsed,
                    generatedSql,
                    decision,
                    blockReason,
                    rowCount,
                    latencyMs
            );
        } catch (Exception ignored) {
            // Do not crash request flow if audit DB insert fails during offline testing
        }
    }

    public List<Map<String, Object>> getTenantAuditLogs(String tenantId, int limit) {
        int safeLimit = Math.max(1, Math.min(limit, 100));
        return controlJdbc.queryForList(
                """
                SELECT audit_id, request_id, username, tenant_id, role, endpoint,
                       natural_language_prompt, tool_used, decision, block_reason,
                       row_count, latency_ms, created_at
                FROM audit_logs
                WHERE tenant_id = ?
                ORDER BY audit_id DESC
                LIMIT ?
                """,
                tenantId,
                safeLimit
        );
    }
}
