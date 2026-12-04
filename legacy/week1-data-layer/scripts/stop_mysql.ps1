#Requires -Version 5.1
<#
.SYNOPSIS
  停止便携版 MySQL（127.0.0.1:3307）。
#>

$ErrorActionPreference = "Stop"

$Version    = "8.0.29"
$MysqlRoot  = Join-Path $env:USERPROFILE ".oj-mysql"
$MysqlHome  = Join-Path $MysqlRoot "mysql-$Version-winx64"
$Ini        = Join-Path $MysqlRoot "my.ini"
$MysqlAdmin = Join-Path $MysqlHome "bin\mysqladmin.exe"

if (-not (Test-Path $MysqlAdmin)) {
    throw "未找到便携版 MySQL：$MysqlHome。"
}

& $MysqlAdmin --defaults-file=$Ini -uroot ping *> $null
if ($LASTEXITCODE -ne 0) {
    Write-Host "MySQL 当前未运行。" -ForegroundColor Yellow
    exit 0
}

Write-Host "[stop] 正在关闭 MySQL ..."
& $MysqlAdmin --defaults-file=$Ini -uroot shutdown
if ($LASTEXITCODE -ne 0) {
    throw "关闭失败，请检查是否有长事务或手动结束 mysqld 进程。"
}

Write-Host "MySQL 已停止。" -ForegroundColor Green
