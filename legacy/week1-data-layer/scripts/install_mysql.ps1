#Requires -Version 5.1
<#
.SYNOPSIS
  安装并启动课程项目专用的便携版 MySQL 8（不写注册表、不装系统服务）。

.DESCRIPTION
  - 下载 MySQL 8.0.29 Windows ZIP 到 %USERPROFILE%\.oj-mysql
  - 解压、初始化数据目录、以 127.0.0.1:3307 启动
  - 创建 oj / oj_test 两个库和开发账号 oj_app
  - 重复执行是安全的：已安装/已初始化/已启动都会跳过

.NOTES
  仅用于本地开发。root 为空密码，oj_app 为开发口令，不要用于生产。
#>

$ErrorActionPreference = "Stop"

$Version     = "8.0.29"
$ArchiveName = "mysql-$Version-winx64.zip"
$DownloadUrl = "https://mirrors.huaweicloud.com/mysql/Downloads/MySQL-8.0/$ArchiveName"
$MysqlRoot   = Join-Path $env:USERPROFILE ".oj-mysql"
$MysqlHome   = Join-Path $MysqlRoot "mysql-$Version-winx64"
$DataDir     = Join-Path $MysqlRoot "data"
$Ini         = Join-Path $MysqlRoot "my.ini"
$Mysqld      = Join-Path $MysqlHome "bin\mysqld.exe"
$Mysql       = Join-Path $MysqlHome "bin\mysql.exe"

Write-Host "== OJ 便携版 MySQL $Version ==" -ForegroundColor Cyan
Write-Host "安装目录：$MysqlRoot"

# ---------------------------------------------------------------------------
# 1. 下载与解压
# ---------------------------------------------------------------------------
if (-not (Test-Path $Mysqld)) {
    $DownloadDir = Join-Path $MysqlRoot "download"
    New-Item -ItemType Directory -Force -Path $DownloadDir | Out-Null
    $Zip = Join-Path $DownloadDir $ArchiveName

    if (-not (Test-Path $Zip) -or (Get-Item $Zip).Length -lt 200MB) {
        Write-Host "[download] $DownloadUrl"
        if (Get-Command curl.exe -ErrorAction SilentlyContinue) {
            & curl.exe -L --retry 3 --connect-timeout 20 -o $Zip $DownloadUrl
            if ($LASTEXITCODE -ne 0) { throw "下载失败，可手动下载 $DownloadUrl 放到 $Zip" }
        } else {
            Invoke-WebRequest -Uri $DownloadUrl -OutFile $Zip
        }
    }

    Write-Host "[extract] $Zip"
    Expand-Archive -Path $Zip -DestinationPath $MysqlRoot -Force
}

if (-not (Test-Path $Mysqld)) {
    throw "解压后仍找不到 $Mysqld，请检查压缩包是否完整。"
}

# ---------------------------------------------------------------------------
# 2. 生成 my.ini
# ---------------------------------------------------------------------------
if (-not (Test-Path $Ini)) {
    $BaseDir = $MysqlHome.Replace('\', '/')
    $DataDirUnix = $DataDir.Replace('\', '/')
    $LogDir = $MysqlRoot.Replace('\', '/')
    @"
[mysqld]
basedir=$BaseDir
datadir=$DataDirUnix
port=3307
bind-address=127.0.0.1
character-set-server=utf8mb4
collation-server=utf8mb4_0900_ai_ci
default-time-zone=+08:00
log-error=$LogDir/mysql-error.log
pid-file=$LogDir/mysqld.pid
mysqlx=0
skip-log-bin

[client]
port=3307
host=127.0.0.1
default-character-set=utf8mb4
"@ | Set-Content -Path $Ini -Encoding ASCII
    Write-Host "[config] 已生成 $Ini"
}

# ---------------------------------------------------------------------------
# 3. 初始化数据目录
# ---------------------------------------------------------------------------
if (-not (Test-Path (Join-Path $DataDir "ibdata1"))) {
    Write-Host "[init] 初始化数据目录（root 空密码，仅本机使用）"
    & $Mysqld --defaults-file=$Ini --initialize-insecure --console
    if ($LASTEXITCODE -ne 0) { throw "MySQL 初始化失败，退出码 $LASTEXITCODE。" }
} else {
    Write-Host "[init] 数据目录已存在，跳过初始化"
}

# ---------------------------------------------------------------------------
# 4. 启动
# ---------------------------------------------------------------------------
& (Join-Path $PSScriptRoot "start_mysql.ps1")

# ---------------------------------------------------------------------------
# 5. 创建库与开发账号
# ---------------------------------------------------------------------------
$BootstrapSql = @"
CREATE DATABASE IF NOT EXISTS oj CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
CREATE DATABASE IF NOT EXISTS oj_test CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
CREATE USER IF NOT EXISTS 'oj_app'@'127.0.0.1' IDENTIFIED BY 'oj_dev_pw_2026';
GRANT ALL PRIVILEGES ON oj.* TO 'oj_app'@'127.0.0.1';
GRANT ALL PRIVILEGES ON oj_test.* TO 'oj_app'@'127.0.0.1';
FLUSH PRIVILEGES;
"@
Write-Host "[bootstrap] 创建 oj / oj_test 与开发账号 oj_app"
& $Mysql --defaults-file=$Ini -uroot --default-character-set=utf8mb4 -e $BootstrapSql
if ($LASTEXITCODE -ne 0) { throw "创建数据库失败。" }

Write-Host ""
Write-Host "MySQL 已就绪：127.0.0.1:3307" -ForegroundColor Green
Write-Host "  管理连接：mysql --defaults-file=`"$Ini`" -uroot"
Write-Host "  应用连接：oj_app / oj_dev_pw_2026，库 oj"
Write-Host "  下一步：powershell -ExecutionPolicy Bypass -File scripts/reset_dev_db.ps1"
