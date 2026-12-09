package com.shivaizer.copilot.controller;

import com.shivaizer.copilot.security.AuthenticatedUser;
import com.shivaizer.copilot.security.RbacPolicyService;
import com.shivaizer.copilot.security.RbacPolicyService.Module;
import com.shivaizer.copilot.service.AuditService;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;

@RestController
@RequestMapping("/api/audit")
public class AuditController {

    private final AuditService auditService;
    private final RbacPolicyService rbac;

    public AuditController(AuditService auditService, RbacPolicyService rbac) {
        this.auditService = auditService;
        this.rbac = rbac;
    }

    @GetMapping("/logs")
    public ResponseEntity<?> logs(
            @AuthenticationPrincipal AuthenticatedUser user,
            @RequestParam(defaultValue = "25") int limit
    ) {
        if (!rbac.isAllowed(user.role(), Module.AUDIT_LOGS)) {
            return ResponseEntity.status(HttpStatus.FORBIDDEN).body(Map.of(
                    "error", "RBAC Denied: Only ADMIN users can view tenant audit logs."
            ));
        }
        return ResponseEntity.ok(auditService.getTenantAuditLogs(user.tenantId(), limit));
    }
}
