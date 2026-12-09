package com.shivaizer.copilot.security;

import io.jsonwebtoken.Claims;
import io.jsonwebtoken.Jwts;
import io.jsonwebtoken.security.Keys;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import javax.crypto.SecretKey;
import java.nio.charset.StandardCharsets;
import java.util.Date;

@Service
public class JwtService {

    private final SecretKey signingKey;
    private final long expirationMs;

    public JwtService(
            @Value("${app.jwt.secret}") String secret,
            @Value("${app.jwt.expiration-ms:28800000}") long expirationMs
    ) {
        byte[] raw = secret.getBytes(StandardCharsets.UTF_8);
        if (raw.length < 32) {
            throw new IllegalArgumentException("JWT_SECRET must be at least 32 bytes for HS256.");
        }
        this.signingKey = Keys.hmacShaKeyFor(raw);
        this.expirationMs = expirationMs;
    }

    public String generateToken(AuthenticatedUser user) {
        Date now = new Date();
        Date exp = new Date(now.getTime() + expirationMs);
        return Jwts.builder()
                .subject(user.username())
                .claim("userId", user.userId())
                .claim("fullName", user.fullName())
                .claim("tenantId", user.tenantId())
                .claim("tenantName", user.tenantName())
                .claim("dbName", user.dbName())
                .claim("role", user.role())
                .issuedAt(now)
                .expiration(exp)
                .signWith(signingKey)
                .compact();
    }

    public AuthenticatedUser parseToken(String token) {
        Claims claims = Jwts.parser()
                .verifyWith(signingKey)
                .build()
                .parseSignedClaims(token)
                .getPayload();

        Number userIdNum = claims.get("userId", Number.class);
        return new AuthenticatedUser(
                userIdNum != null ? userIdNum.longValue() : 0L,
                claims.getSubject(),
                claims.get("fullName", String.class),
                claims.get("tenantId", String.class),
                claims.get("tenantName", String.class),
                claims.get("dbName", String.class),
                claims.get("role", String.class)
        );
    }
}
