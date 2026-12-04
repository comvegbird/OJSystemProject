#Requires -Version 5.1
<#
.SYNOPSIS
  重建开发库 oj：执行 V1 迁移和开发种子数据。

.DESCRIPTION
  会先 DROP DATABASE oj，再 CREATE，然后依次执行：
    db/migrations/V1__core_schema.sql
    db/seed/seed_dev.sql
  只用于本地开发/演示，不要对生产库执行。

.PARAMETER SkipSeed
  只建表，不灌种子数据。
#>

param(
    [switch]$SkipSeed
)

$ErrorActionPreference = "Stop"

$Root      = Split-Path -Parent $PSScriptRoot
$Version   = "8.0.29"
$MysqlRoot = Join-Path $env:USERPROFILE ".oj-mysql"
$MysqlHome = Join-Path $MysqlRoot "mysql-$Version-winx64"
$Ini       = Join-Path $MysqlRoot "my.ini"
$Mysql     = Join-Path $MysqlHome "bin\mysql.exe"
$Migration = Join-Path $Root "db\migrations\V1__core_schema.sql"
$Seed      = Join-Path $Root "db\seed\seed_dev.sql"

& (Join-Path $PSScriptRoot "start_mysql.ps1")

function Invoke-MysqlFile {
    param([string]$File, [string]$Database)
    if (-not (Test-Path $File)) { throw "找不到 SQL 文件：$File" }
    $ErrFile = [IO.Path]::GetTempFileName()
    try {
        $proc = Start-Process -FilePath $Mysql `
            -ArgumentList @("--defaults-file=$Ini", "-uroot", "--default-character-set=utf8mb4", $Database) `
            -RedirectStandardInput $File -RedirectStandardError $ErrFile `
            -NoNewWindow -Wait -PassThru
        if ($proc.ExitCode -ne 0) {
            $detail = Get-Content -Path $ErrFile -Raw -ErrorAction SilentlyContinue
            throw "执行 $File 失败（退出码 $($proc.ExitCode)）：`n$detail"
        }
    } finally {
        Remove-Item -Path $ErrFile -Force -ErrorAction SilentlyContinue
    }
}

Write-Host "[reset] DROP / CREATE DATABASE oj"
& $Mysql --defaults-file=$Ini -uroot -e "DROP DATABASE IF EXISTS oj; CREATE DATABASE oj CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;"
if ($LASTEXITCODE -ne 0) { throw "创建 oj 数据库失败。" }

Write-Host "[reset] 执行迁移：V1__core_schema.sql"
Invoke-MysqlFile -File $Migration -Database "oj"

if (-not $SkipSeed) {
    Write-Host "[reset] 执行种子：seed_dev.sql"
    Invoke-MysqlFile -File $Seed -Database "oj"
}

Write-Host ""
Write-Host "开发库已重建：oj" -ForegroundColor Green
& $Mysql --defaults-file=$Ini -uroot --default-character-set=utf8mb4 -e "SELECT role, COUNT(*) AS accounts FROM oj.user GROUP BY role; SELECT COUNT(*) AS problems FROM oj.problem; SELECT COUNT(*) AS submissions FROM oj.submission;"
