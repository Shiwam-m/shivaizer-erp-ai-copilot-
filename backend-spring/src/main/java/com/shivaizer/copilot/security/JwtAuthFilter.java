package com.shivaizer.copilot.security;

import com.shivaizer.copilot.config.TenantContext;
import com.shivaizer.copilot.service.AuditService;
import io.jsonwebtoken.JwtException;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.http.MediaType;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;
import java.util.List;
import java.util.UUID;

@Component
public class JwtAuthFilter extends OncePerRequestFilter {

    private final JwtService jwtService;
    private final AuditService auditService;

    public JwtAuthFilter(JwtService jwtService, AuditService auditService) {
        this.jwtService = jwtService;
        this.auditService = auditService;
    }

    @Override
    protected void doFilterInternal(
            HttpServletRequest request,
            HttpServletResponse response,
            FilterChain filterChain
    ) throws ServletException, IOException {
        try {
            String authHeader = request.getHeader("Authorization");
            if (authHeader != null && authHeader.startsWith("Bearer ")) {
                String token = authHeader.substring(7).trim();
                AuthenticatedUser user = jwtService.parseToken(token);

                // Zero-trust check: reject client attempts to spoof tenant or role via headers
                String headerTenant = request.getHeader("X-Tenant-Id");
                if (headerTenant != null && !headerTenant.isBlank()
                        && !headerTenant.equalsIgnoreCase(user.tenantId())) {
                    auditService.logDecision(
                            UUID.randomUUID().toString(),
                            user,
                            request.getRequestURI(),
                            null,
                            "spoofing_guard",
                            null,
                            "BLOCKED",
                            "Tenant spoofing attempt: header X-Tenant-Id=" + headerTenant + " != JWT tenant=" + user.tenantId(),
                            0,
                            0
                    );
                    response.setStatus(HttpServletResponse.SC_FORBIDDEN);
                    response.setContentType(MediaType.APPLICATION_JSON_VALUE);
                    response.getWriter().write("{\"error\":\"Tenant spoofing rejected. Server trusts JWT tenant claims only.\"}");
                    return;
                }

                String headerRole = request.getHeader("X-Role");
                if (headerRole != null && !headerRole.isBlank()
                        && !headerRole.equalsIgnoreCase(user.role())) {
                    auditService.logDecision(
                            UUID.randomUUID().toString(),
                            user,
                            request.getRequestURI(),
                            null,
                            "spoofing_guard",
                            null,
                            "BLOCKED",
                            "Role spoofing attempt: header X-Role=" + headerRole + " != JWT role=" + user.role(),
                            0,
                            0
                    );
                    response.setStatus(HttpServletResponse.SC_FORBIDDEN);
                    response.setContentType(MediaType.APPLICATION_JSON_VALUE);
                    response.getWriter().write("{\"error\":\"Role spoofing rejected. Server trusts JWT role claims only.\"}");
                    return;
                }

                TenantContext.setTenantId(user.tenantId());
                var auth = new UsernamePasswordAuthenticationToken(
                        user,
                        null,
                        List.of(new SimpleGrantedAuthority("ROLE_" + user.role()))
                );
                SecurityContextHolder.getContext().setAuthentication(auth);
            }
            filterChain.doFilter(request, response);
        } catch (JwtException | IllegalArgumentException ex) {
            SecurityContextHolder.clearContext();
            response.setStatus(HttpServletResponse.SC_UNAUTHORIZED);
            response.setContentType(MediaType.APPLICATION_JSON_VALUE);
            response.getWriter().write("{\"error\":\"Invalid or expired JWT token.\"}");
        } finally {
            TenantContext.clear();
        }
    }
}
