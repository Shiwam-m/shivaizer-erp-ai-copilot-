package com.shivaizer.copilot.security;

public record AuthenticatedUser(
        long userId,
        String username,
        String fullName,
        String tenantId,
        String tenantName,
        String dbName,
        String role
) {
}
