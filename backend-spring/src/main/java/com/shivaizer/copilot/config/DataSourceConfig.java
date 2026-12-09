package com.shivaizer.copilot.config;

import com.zaxxer.hikari.HikariDataSource;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Profile;
import org.springframework.jdbc.core.JdbcTemplate;

import javax.sql.DataSource;
import java.util.HashMap;
import java.util.Map;

@Configuration
@Profile("!test")
public class DataSourceConfig {

    @Value("${app.mysql.host}")
    private String host;

    @Value("${app.mysql.port}")
    private int port;

    @Value("${app.mysql.username}")
    private String username;

    @Value("${app.mysql.password:}")
    private String password;

    @Value("${app.mysql.control-db}")
    private String controlDb;

    @Value("${app.mysql.tenant-alpha-db}")
    private String tenantAlphaDb;

    @Value("${app.mysql.tenant-beta-db}")
    private String tenantBetaDb;

    private DataSource buildPool(String dbName, String poolName) {
        HikariDataSource ds = new HikariDataSource();
        ds.setPoolName(poolName);
        ds.setDriverClassName("com.mysql.cj.jdbc.Driver");
        ds.setJdbcUrl(String.format(
                "jdbc:mysql://%s:%d/%s?useSSL=false&allowPublicKeyRetrieval=true&serverTimezone=UTC",
                host, port, dbName
        ));
        ds.setUsername(username);
        ds.setPassword(password);
        ds.setMaximumPoolSize(6);
        ds.setInitializationFailTimeout(-1);
        return ds;
    }

    @Bean(name = "controlDataSource")
    public DataSource controlDataSource() {
        return buildPool(controlDb, "hikari-control");
    }

    @Bean(name = "controlJdbcTemplate")
    public JdbcTemplate controlJdbcTemplate(@Qualifier("controlDataSource") DataSource ds) {
        return new JdbcTemplate(ds);
    }

    @Bean(name = "tenantRoutingDataSource")
    public DataSource tenantRoutingDataSource() {
        TenantRoutingDataSource router = new TenantRoutingDataSource();
        Map<Object, Object> targets = new HashMap<>();
        DataSource alphaDs = buildPool(tenantAlphaDb, "hikari-tenant-alpha");
        DataSource betaDs = buildPool(tenantBetaDb, "hikari-tenant-beta");
        targets.put("tenant_alpha", alphaDs);
        targets.put("tenant_beta", betaDs);
        router.setTargetDataSources(targets);
        router.setDefaultTargetDataSource(alphaDs);
        router.afterPropertiesSet();
        return router;
    }

    @Bean(name = "tenantJdbcTemplate")
    public JdbcTemplate tenantJdbcTemplate(@Qualifier("tenantRoutingDataSource") DataSource ds) {
        return new JdbcTemplate(ds);
    }
}
