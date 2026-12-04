#Requires -Version 5.1
<#
.SYNOPSIS
  启动便携版 MySQL（127.0.0.1:3307）。已在运行则直接返回。
#>

$ErrorActionPreference = "Stop"

$Version   = "8.0.29"
$MysqlRoot = Join-Path $env:USERPROFILE ".oj-mysql"
$MysqlHome = Join-Path $MysqlRoot "mysql-$Version-winx64"
$Ini       = Join-Path $MysqlRoot "my.ini"
$Mysqld    = Join-Path $MysqlHome "bin\mysqld.exe"
$MysqlAdmin = Join-Path $MysqlHome "bin\mysqladmin.exe"

if (-not (Test-Path $Mysqld)) {
    throw "未找到便携版 MySQL：$Mysqld。请先运行 scripts/install_mysql.ps1。"
}

function Test-MysqlAlive {
    & $MysqlAdmin --defaults-file=$Ini -uroot ping *> $null
    return ($LASTEXITCODE -eq 0)
}

if (Test-MysqlAlive) {
    Write-Host "MySQL 已在运行：127.0.0.1:3307" -ForegroundColor Green
    exit 0
}

Write-Host "[start] $Mysqld"
Start-Process -FilePath $Mysqld -ArgumentList "--defaults-file=$Ini" -WindowStyle Hidden

for ($i = 0; $i -lt 60; $i++) {
    Start-Sleep -Milliseconds 500
    if (Test-MysqlAlive) {
        Write-Host "MySQL 启动完成：127.0.0.1:3307" -ForegroundColor Green
        exit 0
    }
}

$ErrLog = Join-Path $MysqlRoot "mysql-error.log"
throw "MySQL 启动超时。请查看 $ErrLog"
