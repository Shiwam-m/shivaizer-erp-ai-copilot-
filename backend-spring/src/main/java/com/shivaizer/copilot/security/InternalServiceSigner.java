package com.shivaizer.copilot.security;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;
import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.Base64;
import java.util.Map;
import java.util.TreeMap;

/**
 * Signs internal Spring Boot -> FastAPI requests with HMAC-SHA256 so FastAPI
 * never accepts unauthenticated or client-forged tenant/role headers.
 */
@Service
public class InternalServiceSigner {

    private final byte[] secretBytes;
    private final ObjectMapper objectMapper = new ObjectMapper();

    public InternalServiceSigner(@Value("${app.internal.secret}") String internalSecret) {
        this.secretBytes = internalSecret.getBytes(StandardCharsets.UTF_8);
    }

    public String sign(AuthenticatedUser user, String requestId) {
        try {
            Map<String, Object> payload = new TreeMap<>();
            payload.put("iat", Instant.now().getEpochSecond());
            payload.put("request_id", requestId);
            payload.put("role", user.role());
            payload.put("tenant_id", user.tenantId());
            payload.put("user_id", user.userId());
            payload.put("username", user.username());

            byte[] jsonBytes = objectMapper.writeValueAsBytes(payload);
            String encoded = Base64.getUrlEncoder().withoutPadding().encodeToString(jsonBytes);

            Mac mac = Mac.getInstance("HmacSHA256");
            mac.init(new SecretKeySpec(secretBytes, "HmacSHA256"));
            byte[] digest = mac.doFinal(encoded.getBytes(StandardCharsets.US_ASCII));

            StringBuilder hex = new StringBuilder(digest.length * 2);
            for (byte b : digest) {
                hex.append(String.format("%02x", b));
            }
            return encoded + "." + hex;
        } catch (Exception ex) {
            throw new IllegalStateException("Failed to sign internal service token", ex);
        }
    }
}
