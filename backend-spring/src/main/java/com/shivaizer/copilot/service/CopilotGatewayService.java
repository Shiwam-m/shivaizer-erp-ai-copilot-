package com.shivaizer.copilot.service;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.shivaizer.copilot.security.AuthenticatedUser;
import com.shivaizer.copilot.security.InternalServiceSigner;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.stereotype.Service;
import org.springframework.web.client.HttpStatusCodeException;
import org.springframework.web.client.RestClient;

import java.util.Map;
import java.util.UUID;

@Service
public class CopilotGatewayService {

    private final RestClient restClient;
    private final InternalServiceSigner signer;
    private final AuditService auditService;
    private final ObjectMapper objectMapper = new ObjectMapper();

    public CopilotGatewayService(
            @Value("${app.ai-service.url:http://localhost:8000}") String aiServiceUrl,
            InternalServiceSigner signer,
            AuditService auditService
    ) {
        this.restClient = RestClient.builder()
                .baseUrl(aiServiceUrl)
                .requestFactory(new SimpleClientHttpRequestFactory())
                .build();
        this.signer = signer;
        this.auditService = auditService;
    }

    public ResponseEntity<JsonNode> askCopilot(AuthenticatedUser user, String prompt) {
        String requestId = UUID.randomUUID().toString();
        String serviceAuth = signer.sign(user, requestId);

        try {
            String jsonPayload = objectMapper.writeValueAsString(Map.of("prompt", prompt));
            JsonNode body = restClient.post()
                    .uri("/internal/v1/copilot/query")
                    .header("X-Service-Auth", serviceAuth)
                    .contentType(MediaType.APPLICATION_JSON)
                    .body(jsonPayload)
                    .retrieve()
                    .body(JsonNode.class);

            recordTrace(requestId, user, prompt, body, "ALLOWED");
            return ResponseEntity.ok(body);
        } catch (HttpStatusCodeException ex) {
            try {
                JsonNode errBody = objectMapper.readTree(ex.getResponseBodyAsString());
                recordTrace(requestId, user, prompt, errBody, "BLOCKED");
                return ResponseEntity.status(ex.getStatusCode()).body(errBody);
            } catch (Exception parseEx) {
                auditService.logDecision(
                        requestId, user, "/api/copilot/ask", prompt,
                        null, null, "BLOCKED", ex.getMessage(), 0, 0
                );
                return ResponseEntity.status(ex.getStatusCode()).build();
            }
        } catch (Exception ex) {
            throw new IllegalStateException("Failed to reach AI Copilot service", ex);
        }
    }

    public ResponseEntity<JsonNode> getCapabilities(AuthenticatedUser user) {
        String requestId = UUID.randomUUID().toString();
        String serviceAuth = signer.sign(user, requestId);
        JsonNode body = restClient.get()
                .uri("/internal/v1/copilot/capabilities")
                .header("X-Service-Auth", serviceAuth)
                .retrieve()
                .body(JsonNode.class);
        return ResponseEntity.ok(body);
    }

    private void recordTrace(
            String requestId,
            AuthenticatedUser user,
            String prompt,
            JsonNode body,
            String defaultDecision
    ) {
        if (body == null) {
            return;
        }
        JsonNode trace = body.path("security_trace");
        String decision = trace.path("rbac_decision").asText(defaultDecision);
        String toolUsed = trace.path("tool_used").asText(null);
        String sql = trace.path("validated_sql").asText(null);
        String blockReason = trace.path("block_reason").asText(null);
        int latencyMs = trace.path("latency_ms").asInt(0);
        int rowCount = body.path("table_rows").isArray() ? body.path("table_rows").size() : 0;

        auditService.logDecision(
                requestId,
                user,
                "/api/copilot/ask",
                prompt,
                toolUsed,
                sql,
                decision,
                blockReason,
                rowCount,
                latencyMs
        );
    }
}
