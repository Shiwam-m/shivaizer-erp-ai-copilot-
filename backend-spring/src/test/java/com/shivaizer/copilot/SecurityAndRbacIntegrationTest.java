package com.shivaizer.copilot;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.shivaizer.copilot.security.AuthenticatedUser;
import com.shivaizer.copilot.security.InternalServiceSigner;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.context.annotation.Import;
import org.springframework.http.MediaType;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.MvcResult;

import static org.hamcrest.Matchers.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
@Import(TestDataSourceConfig.class)
class SecurityAndRbacIntegrationTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private ObjectMapper objectMapper;

    @Autowired
    private InternalServiceSigner signer;

    private String login(String username, String password) throws Exception {
        MvcResult res = mockMvc.perform(post("/api/auth/login")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"username\":\"" + username + "\",\"password\":\"" + password + "\"}"))
                .andExpect(status().isOk())
                .andReturn();
        JsonNode json = objectMapper.readTree(res.getResponse().getContentAsString());
        return json.get("token").asText();
    }

    @Test
    void unauthenticatedRequestsAreRejected() throws Exception {
        mockMvc.perform(get("/api/erp/overview"))
                .andExpect(status().isUnauthorized());
    }

    @Test
    void invalidPasswordReturnsUnauthorized() throws Exception {
        mockMvc.perform(post("/api/auth/login")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"username\":\"alpha_admin\",\"password\":\"WrongPass\"}"))
                .andExpect(status().isUnauthorized());
    }

    @Test
    void tenantRoutingIsolatesAlphaAndBetaRecords() throws Exception {
        String alphaToken = login("alpha_admin", "Alpha@2026");
        String betaToken = login("beta_admin", "Beta@2026");

        mockMvc.perform(get("/api/erp/sales")
                        .header("Authorization", "Bearer " + alphaToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[0].customer_name").value("Bharat Heavy Engineering"))
                .andExpect(jsonPath("$[?(@.customer_name == 'Sentinel_Beta_Customer_XYZ')]").isEmpty());

        mockMvc.perform(get("/api/erp/sales")
                        .header("Authorization", "Bearer " + betaToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[0].customer_name").value("Sentinel_Beta_Customer_XYZ"));
    }

    @Test
    void spoofedTenantOrRoleHeadersAreBlockedWith403() throws Exception {
        String alphaSalesToken = login("alpha_sales", "Alpha@2026");

        mockMvc.perform(get("/api/erp/sales")
                        .header("Authorization", "Bearer " + alphaSalesToken)
                        .header("X-Tenant-Id", "tenant_beta"))
                .andExpect(status().isForbidden())
                .andExpect(jsonPath("$.error", containsString("Tenant spoofing")));

        mockMvc.perform(get("/api/erp/sales")
                        .header("Authorization", "Bearer " + alphaSalesToken)
                        .header("X-Role", "ADMIN"))
                .andExpect(status().isForbidden())
                .andExpect(jsonPath("$.error", containsString("Role spoofing")));
    }

    @Test
    void rbacEnforcesRoleBoundariesAndColumnMasking() throws Exception {
        String salesToken = login("alpha_sales", "Alpha@2026");
        String purchaseToken = login("alpha_purchase", "Alpha@2026");
        String viewerToken = login("alpha_viewer", "Alpha@2026");

        // SALES can read sales & inventory (without unit_cost), blocked from purchases & vendors
        mockMvc.perform(get("/api/erp/sales").header("Authorization", "Bearer " + salesToken))
                .andExpect(status().isOk());
        mockMvc.perform(get("/api/erp/inventory").header("Authorization", "Bearer " + salesToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[0].unit_cost").doesNotExist())
                .andExpect(jsonPath("$[0].selling_price").exists());
        mockMvc.perform(get("/api/erp/purchases").header("Authorization", "Bearer " + salesToken))
                .andExpect(status().isForbidden());
        mockMvc.perform(get("/api/erp/vendors").header("Authorization", "Bearer " + salesToken))
                .andExpect(status().isForbidden());

        // PURCHASE can read purchases & vendors & inventory (without selling_price), blocked from sales
        mockMvc.perform(get("/api/erp/purchases").header("Authorization", "Bearer " + purchaseToken))
                .andExpect(status().isOk());
        mockMvc.perform(get("/api/erp/vendors").header("Authorization", "Bearer " + purchaseToken))
                .andExpect(status().isOk());
        mockMvc.perform(get("/api/erp/inventory").header("Authorization", "Bearer " + purchaseToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[0].selling_price").doesNotExist())
                .andExpect(jsonPath("$[0].unit_cost").exists());
        mockMvc.perform(get("/api/erp/sales").header("Authorization", "Bearer " + purchaseToken))
                .andExpect(status().isForbidden());

        // VIEWER can only read overview/inventory (no unit_cost or selling_price), blocked from sales/purchases/vendors/audit
        mockMvc.perform(get("/api/erp/inventory").header("Authorization", "Bearer " + viewerToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[0].unit_cost").doesNotExist())
                .andExpect(jsonPath("$[0].selling_price").doesNotExist());
        mockMvc.perform(get("/api/erp/sales").header("Authorization", "Bearer " + viewerToken))
                .andExpect(status().isForbidden());
        mockMvc.perform(get("/api/erp/purchases").header("Authorization", "Bearer " + viewerToken))
                .andExpect(status().isForbidden());
        mockMvc.perform(get("/api/audit/logs").header("Authorization", "Bearer " + viewerToken))
                .andExpect(status().isForbidden());
    }

    @Test
    void auditLogsAreAdminOnlyAndTenantScoped() throws Exception {
        String alphaSales = login("alpha_sales", "Alpha@2026");
        String alphaAdmin = login("alpha_admin", "Alpha@2026");
        String betaAdmin = login("beta_admin", "Beta@2026");

        // Trigger a blocked request in tenant_alpha
        mockMvc.perform(get("/api/erp/purchases").header("Authorization", "Bearer " + alphaSales))
                .andExpect(status().isForbidden());

        mockMvc.perform(get("/api/audit/logs").header("Authorization", "Bearer " + alphaAdmin))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[0].tenant_id").value("tenant_alpha"))
                .andExpect(jsonPath("$[0].decision").value("BLOCKED"));

        mockMvc.perform(get("/api/audit/logs").header("Authorization", "Bearer " + betaAdmin))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[?(@.tenant_id == 'tenant_alpha')]").isEmpty());
    }

    @Test
    void internalServiceSignerProducesDotDelimitedHmacToken() {
        AuthenticatedUser u = new AuthenticatedUser(1, "alpha_admin", "Admin", "tenant_alpha", "Apex", "shivaizer_tenant_alpha", "ADMIN");
        String token = signer.sign(u, "req-123");
        assertTrue(token.contains("."));
        assertEquals(64, token.split("\\.")[1].length());
    }
}
