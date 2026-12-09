package com.shivaizer.copilot.controller;

import com.shivaizer.copilot.security.AuthenticatedUser;
import com.shivaizer.copilot.security.RbacPolicyService;
import com.shivaizer.copilot.security.RbacPolicyService.Module;
import com.shivaizer.copilot.service.AuditService;
import com.shivaizer.copilot.service.ErpService;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;
import java.util.UUID;

@RestController
@RequestMapping("/api/erp")
public class ErpController {

    private final ErpService erpService;
    private final RbacPolicyService rbac;
    private final AuditService auditService;

    public ErpController(ErpService erpService, RbacPolicyService rbac, AuditService auditService) {
        this.erpService = erpService;
        this.rbac = rbac;
        this.auditService = auditService;
    }

    private ResponseEntity<?> deny(AuthenticatedUser user, String endpoint, Module module) {
        String msg = String.format(
                "RBAC Denied: Role '%s' cannot access ERP module '%s'.",
                user.role(), module.name()
        );
        auditService.logDecision(
                UUID.randomUUID().toString(), user, endpoint, null,
                "rest_erp_api", null, "BLOCKED", msg, 0, 0
        );
        return ResponseEntity.status(HttpStatus.FORBIDDEN).body(Map.of(
                "error", msg,
                "tenantId", user.tenantId(),
                "role", user.role()
        ));
    }

    @GetMapping("/overview")
    public ResponseEntity<?> overview(@AuthenticationPrincipal AuthenticatedUser user) {
        return ResponseEntity.ok(erpService.getRoleScopedOverview(user));
    }

    @GetMapping("/inventory")
    public ResponseEntity<?> inventory(@AuthenticationPrincipal AuthenticatedUser user) {
        if (!rbac.isAllowed(user.role(), Module.INVENTORY)) {
            return deny(user, "/api/erp/inventory", Module.INVENTORY);
        }
        return ResponseEntity.ok(erpService.getInventory(user));
    }

    @GetMapping("/sales")
    public ResponseEntity<?> sales(@AuthenticationPrincipal AuthenticatedUser user) {
        if (!rbac.isAllowed(user.role(), Module.SALES)) {
            return deny(user, "/api/erp/sales", Module.SALES);
        }
        return ResponseEntity.ok(erpService.getSalesOrders());
    }

    @GetMapping("/purchases")
    public ResponseEntity<?> purchases(@AuthenticationPrincipal AuthenticatedUser user) {
        if (!rbac.isAllowed(user.role(), Module.PURCHASES)) {
            return deny(user, "/api/erp/purchases", Module.PURCHASES);
        }
        return ResponseEntity.ok(erpService.getPurchaseOrders());
    }

    @GetMapping("/vendors")
    public ResponseEntity<?> vendors(@AuthenticationPrincipal AuthenticatedUser user) {
        if (!rbac.isAllowed(user.role(), Module.VENDORS)) {
            return deny(user, "/api/erp/vendors", Module.VENDORS);
        }
        return ResponseEntity.ok(erpService.getVendors());
    }
}
