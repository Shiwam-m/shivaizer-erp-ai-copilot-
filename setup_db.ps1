# ==============================================================================
# Load schema.sql and seed_data.sql into local MySQL 8.0 and verify isolation
# ==============================================================================
$ErrorActionPreference = "Stop"

if (-not (Test-Path ".env")) {
    throw ".env file not found. Copy .env.example to .env and set MYSQL_ADMIN_PASSWORD."
}

$envVars = @{}
Get-Content ".env" | ForEach-Object {
    if ($_ -match '^\s*([^#=]+?)\s*=\s*(.*)\s*$') {
        $envVars[$matches[1]] = $matches[2]
    }
}

$mysqlExe = "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe"
if (-not (Test-Path $mysqlExe)) {
    $cmd = Get-Command mysql -ErrorAction SilentlyContinue
    if ($cmd) { $mysqlExe = $cmd.Source } else { throw "mysql.exe not found." }
}

$dbHost = $envVars["MYSQL_HOST"]
$dbPort = $envVars["MYSQL_PORT"]
$adminUser = $envVars["MYSQL_ADMIN_USER"]
$adminPass = $envVars["MYSQL_ADMIN_PASSWORD"]

if ([string]::IsNullOrWhiteSpace($adminPass)) {
    Write-Host "MYSQL_ADMIN_PASSWORD is empty in .env. Please add your local MySQL root password to .env and re-run .\setup_db.ps1" -ForegroundColor Yellow
    exit 1
}

$env:MYSQL_PWD = $adminPass
try {
    Write-Host "[1/3] Applying schema.sql..." -ForegroundColor Cyan
    Get-Content -Raw "schema.sql" | & $mysqlExe -h $dbHost -P $dbPort -u $adminUser

    Write-Host "[2/3] Applying seed_data.sql..." -ForegroundColor Cyan
    Get-Content -Raw "seed_data.sql" | & $mysqlExe -h $dbHost -P $dbPort -u $adminUser

    Write-Host "[3/3] Verifying row counts..." -ForegroundColor Cyan
    & $mysqlExe -h $dbHost -P $dbPort -u $adminUser -e "
        SELECT 'tenants' AS tbl, COUNT(*) AS cnt FROM shivaizer_control.tenants
        UNION ALL SELECT 'users', COUNT(*) FROM shivaizer_control.users
        UNION ALL SELECT 'alpha_items', COUNT(*) FROM shivaizer_tenant_alpha.items
        UNION ALL SELECT 'alpha_sales_orders', COUNT(*) FROM shivaizer_tenant_alpha.sales_orders
        UNION ALL SELECT 'beta_items', COUNT(*) FROM shivaizer_tenant_beta.items
        UNION ALL SELECT 'beta_sales_orders', COUNT(*) FROM shivaizer_tenant_beta.sales_orders;
    "
}
finally {
    Remove-Item Env:MYSQL_PWD -ErrorAction SilentlyContinue
}

# Verify physical read-only user isolation
Write-Host "[Isolation Check] Testing copilot_alpha cannot read shivaizer_tenant_beta..." -ForegroundColor Cyan
$env:MYSQL_PWD = $envVars["MYSQL_COPILOT_ALPHA_PASSWORD"]
$alphaCrossResult = cmd /c "`"$mysqlExe`" -h $dbHost -P $dbPort -u $($envVars['MYSQL_COPILOT_ALPHA_USER']) -e `"SELECT COUNT(*) FROM shivaizer_tenant_beta.sales_orders;`" 2>&1"
Remove-Item Env:MYSQL_PWD -ErrorAction SilentlyContinue
if ($LASTEXITCODE -ne 0) {
    Write-Host "PASS: copilot_alpha blocked from shivaizer_tenant_beta ($alphaCrossResult)" -ForegroundColor Green
} else {
    throw "FAIL: copilot_alpha was able to read shivaizer_tenant_beta!"
}
