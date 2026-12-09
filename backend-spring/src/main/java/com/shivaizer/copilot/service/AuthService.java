package com.shivaizer.copilot.service;

import com.shivaizer.copilot.security.AuthenticatedUser;
import com.shivaizer.copilot.security.JwtService;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.dao.EmptyResultDataAccessException;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.Map;

@Service
public class AuthService {

    private final JdbcTemplate controlJdbc;
    private final PasswordEncoder passwordEncoder;
    private final JwtService jwtService;

    public AuthService(
            @Qualifier("controlJdbcTemplate") JdbcTemplate controlJdbc,
            PasswordEncoder passwordEncoder,
            JwtService jwtService
    ) {
        this.controlJdbc = controlJdbc;
        this.passwordEncoder = passwordEncoder;
        this.jwtService = jwtService;
    }

    public record LoginResult(String token, AuthenticatedUser user) {
    }

    public LoginResult authenticate(String username, String rawPassword) {
        try {
            Map<String, Object> row = controlJdbc.queryForMap(
                    """
                    SELECT u.user_id, u.username, u.full_name, u.password_hash, u.role, u.is_active,
                           t.tenant_id, t.tenant_name, t.db_name, t.is_active AS tenant_active
                    FROM users u
                    JOIN tenants t ON u.tenant_id = t.tenant_id
                    WHERE u.username = ?
                    """,
                    username
            );

            boolean userActive = Boolean.TRUE.equals(row.get("is_active"))
                    || (row.get("is_active") instanceof Number n && n.intValue() == 1);
            boolean tenantActive = Boolean.TRUE.equals(row.get("tenant_active"))
                    || (row.get("tenant_active") instanceof Number n && n.intValue() == 1);

            if (!userActive || !tenantActive) {
                throw new IllegalArgumentException("User or tenant is inactive.");
            }

            String storedHash = String.valueOf(row.get("password_hash"));
            if (!passwordEncoder.matches(rawPassword, storedHash)) {
                throw new IllegalArgumentException("Invalid username or password.");
            }

            AuthenticatedUser user = new AuthenticatedUser(
                    ((Number) row.get("user_id")).longValue(),
                    String.valueOf(row.get("username")),
                    String.valueOf(row.get("full_name")),
                    String.valueOf(row.get("tenant_id")),
                    String.valueOf(row.get("tenant_name")),
                    String.valueOf(row.get("db_name")),
                    String.valueOf(row.get("role"))
            );
            String token = jwtService.generateToken(user);
            return new LoginResult(token, user);
        } catch (EmptyResultDataAccessException ex) {
            throw new IllegalArgumentException("Invalid username or password.");
        }
    }

    public List<Map<String, Object>> listDemoAccounts() {
        return controlJdbc.queryForList(
                """
                SELECT u.username, u.full_name, u.role, u.tenant_id, t.tenant_name
                FROM users u
                JOIN tenants t ON u.tenant_id = t.tenant_id
                WHERE u.is_active = TRUE AND t.is_active = TRUE
                ORDER BY u.tenant_id ASC, u.user_id ASC
                """
        );
    }
}
