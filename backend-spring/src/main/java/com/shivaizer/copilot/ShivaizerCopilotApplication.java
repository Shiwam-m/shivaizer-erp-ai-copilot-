package com.shivaizer.copilot;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.autoconfigure.jdbc.DataSourceAutoConfiguration;

@SpringBootApplication(exclude = {DataSourceAutoConfiguration.class})
public class ShivaizerCopilotApplication {

    public static void main(String[] args) {
        SpringApplication.run(ShivaizerCopilotApplication.class, args);
    }
}
