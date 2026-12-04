#Requires -Version 5.1
<#
.SYNOPSIS
  启动 MySQL 并运行第 1 周数据测试，生成 docs/05-数据测试报告.md。
#>

$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
& (Join-Path $PSScriptRoot "start_mysql.ps1")

Push-Location $Root
try {
    $pythonArgs = @("-X", "utf8", "db/tests/run_data_tests.py", "--report", "docs/05-数据测试报告.md")
    & python @pythonArgs
    $code = $LASTEXITCODE
} finally {
    Pop-Location
}

exit $code
