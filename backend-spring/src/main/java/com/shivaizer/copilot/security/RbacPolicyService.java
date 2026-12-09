package com.shivaizer.copilot.security;

import org.springframework.stereotype.Service;

import java.util.Map;
import java.util.Set;

/**
 * Backend-enforced RBAC policy matrix for Spring Boot ERP REST endpoints.
 */
@Service
public class RbacPolicyService {

    public enum Module {
        OVERVIEW,
        SALES,
        PURCHASES,
        VENDORS,
        INVENTORY,
        AUDIT_LOGS
    }

    private static final Map<String, Set<Module>> ROLE_MODULES = Map.of(
            "ADMIN", Set.of(Module.OVERVIEW, Module.SALES, Module.PURCHASES, Module.VENDORS, Module.INVENTORY, Module.AUDIT_LOGS),
            "SALES", Set.of(Module.OVERVIEW, Module.SALES, Module.INVENTORY),
            "PURCHASE", Set.of(Module.OVERVIEW, Module.PURCHASES, Module.VENDORS, Module.INVENTORY),
            "VIEWER", Set.of(Module.OVERVIEW, Module.INVENTORY)
    );

    public boolean isAllowed(String role, Module module) {
        if (role == null) {
            return false;
        }
        Set<Module> allowed = ROLE_MODULES.get(role.toUpperCase());
        return allowed != null && allowed.contains(module);
    }

    public boolean canViewFinancialCosts(String role) {
        return "ADMIN".equalsIgnoreCase(role) || "PURCHASE".equalsIgnoreCase(role);
    }

    public boolean canViewSellingPrices(String role) {
        return "ADMIN".equalsIgnoreCase(role) || "SALES".equalsIgnoreCase(role);
    }
}
