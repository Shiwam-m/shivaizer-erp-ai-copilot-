package com.shivaizer.copilot.controller;

import com.shivaizer.copilot.security.AuthenticatedUser;
import com.shivaizer.copilot.service.CopilotGatewayService;
import jakarta.validation.constraints.NotBlank;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/copilot")
public class CopilotController {

    private final CopilotGatewayService copilotGateway;

    public CopilotController(CopilotGatewayService copilotGateway) {
        this.copilotGateway = copilotGateway;
    }

    public record AskRequest(@NotBlank String prompt) {
    }

    @PostMapping("/ask")
    public ResponseEntity<?> ask(
            @AuthenticationPrincipal AuthenticatedUser user,
            @RequestBody AskRequest request
    ) {
        return copilotGateway.askCopilot(user, request.prompt());
    }

    @GetMapping("/capabilities")
    public ResponseEntity<?> capabilities(@AuthenticationPrincipal AuthenticatedUser user) {
        return copilotGateway.getCapabilities(user);
    }
}
