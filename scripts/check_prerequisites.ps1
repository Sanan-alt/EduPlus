# SPAS database prerequisite bootstrapper
# Runs elevated from RUN_SPAS.bat. It detects SQL Server Express and MongoDB,
# prompts before installing missing prerequisites, and rolls back prerequisites
# that THIS launcher installed if a later installation step fails.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationFramework

function Show-Message([string]$text,[string]$title='SPAS Setup',[System.Windows.MessageBoxButton]$buttons=[System.Windows.MessageBoxButton]::OK,[System.Windows.MessageBoxImage]$icon=[System.Windows.MessageBoxImage]::Information) {
    return [System.Windows.MessageBox]::Show($text,$title,$buttons,$icon)
}

function Test-SqlExpress {
    $svc = Get-Service -Name 'MSSQL$SQLEXPRESS' -ErrorAction SilentlyContinue
    if ($svc) { if ($svc.Status -ne 'Running') { try { Start-Service -Name 'MSSQL$SQLEXPRESS' -ErrorAction Stop } catch {} }; return $true }
    # Registry fallback: accept an installed SQL Server Express whose service name is discoverable.
    $instances = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Microsoft SQL Server\Instance Names\SQL' -ErrorAction SilentlyContinue
    if ($instances -and ($instances.PSObject.Properties.Name -contains 'SQLEXPRESS')) {
        $svc2 = Get-Service -Name 'MSSQL$SQLEXPRESS' -ErrorAction SilentlyContinue
        if ($svc2) { if ($svc2.Status -ne 'Running') { try { Start-Service $svc2.Name -ErrorAction SilentlyContinue } catch {} }; return $true }
    }
    return $false
}

function Test-Mongo {
    $names = @('MongoDB','MongoDBServer')
    foreach($n in $names) {
        $svc=Get-Service -Name $n -ErrorAction SilentlyContinue
        if($svc) { if($svc.Status -ne 'Running') { try { Start-Service $n -ErrorAction Stop } catch {} }; return $true }
    }
    # Some MongoDB installations are ZIP/manual installs and do not register a service.
    # If mongod.exe exists, verify/start a local server on the default port.
    $exe = Get-ChildItem 'C:\Program Files\MongoDB\Server\*\bin\mongod.exe' -ErrorAction SilentlyContinue | Select-Object -First 1
    if($exe) {
        $tcp = Test-NetConnection -ComputerName '127.0.0.1' -Port 27017 -InformationLevel Quiet -WarningAction SilentlyContinue
        if($tcp) { return $true }
        try {
            New-Item -ItemType Directory -Force -Path 'C:\data\db' | Out-Null
            Start-Process -FilePath $exe.FullName -ArgumentList '--dbpath=C:\data\db' -WindowStyle Hidden
            Start-Sleep -Seconds 3
            return [bool](Test-NetConnection -ComputerName '127.0.0.1' -Port 27017 -InformationLevel Quiet -WarningAction SilentlyContinue)
        } catch { return $false }
    }
    return $false
}

function Test-Winget {
    try { Get-Command winget.exe -ErrorAction Stop | Out-Null; return $true } catch { return $false }
}

$sqlOK=Test-SqlExpress
$mongoOK=Test-Mongo

if($sqlOK -and $mongoOK) {
    Write-Host '[OK] SQL Server Express and MongoDB are available.'
    exit 0
}

$missing=@()
if(-not $sqlOK){$missing+='Microsoft SQL Server Express (instance SQLEXPRESS)'}
if(-not $mongoOK){$missing+='MongoDB Community Server'}
$missingText=($missing -join "`n  - ")

$answer=Show-Message ("SPAS cannot start yet because these required database components were not found:`n`n  - $missingText`n`nDo you want SPAS to install the missing components now?`n`nYes = download/install them using Windows Package Manager and continue.`nNo = run SPAS in Offline File Storage Mode. No database installer will be left behind.") 'SPAS - Required Database Components' ([System.Windows.MessageBoxButton]::YesNo) ([System.Windows.MessageBoxImage]::Warning)
if($answer -ne [System.Windows.MessageBoxResult]::Yes) {
    Show-Message 'Database installation was declined. SPAS will continue in Offline File Storage Mode. Your data will be stored in recognizable local CSV/JSON files and activity logs, and can be migrated into SQL Server/MongoDB later.' 'SPAS - Offline Mode' ([System.Windows.MessageBoxButton]::OK) ([System.Windows.MessageBoxImage]::Information) | Out-Null
    exit 20
}

if(-not (Test-Winget)) {
    Show-Message 'Windows Package Manager (winget) is not available on this PC. SPAS cannot safely automate the prerequisite installation. Please install/update App Installer (winget) from Microsoft Store, then run SPAS again.' 'SPAS - winget Required' ([System.Windows.MessageBoxButton]::OK) ([System.Windows.MessageBoxImage]::Error) | Out-Null
    exit 21
}

$installedByUs=@()
try {
    if(-not $sqlOK) {
        Write-Host '[INSTALL] Microsoft SQL Server 2022 Express...'
        & winget install --id Microsoft.SQLServer.2022.Express --exact --accept-package-agreements --accept-source-agreements 
        if($LASTEXITCODE -ne 0) { throw "SQL Server installation failed with exit code $LASTEXITCODE." }
        $installedByUs += 'Microsoft.SQLServer.2022.Express'
    }
    if(-not $mongoOK) {
        Write-Host '[INSTALL] MongoDB Community Server...'
        & winget install --id MongoDB.Server --exact --accept-package-agreements --accept-source-agreements 
        if($LASTEXITCODE -ne 0) { throw "MongoDB installation failed with exit code $LASTEXITCODE." }
        $installedByUs += 'MongoDB.Server'
    }
} catch {
    Write-Host "[ERROR] $_"
    Show-Message ("A required database installation failed.`n`n$($_.Exception.Message)`n`nSPAS will try to remove only the prerequisite packages that this launcher installed during this attempt, then stop.") 'SPAS - Installation Failed' ([System.Windows.MessageBoxButton]::OK) ([System.Windows.MessageBoxImage]::Error) | Out-Null
    foreach($pkg in $installedByUs) {
        try { & winget uninstall --id $pkg --exact --silent --accept-source-agreements  | Out-Null } catch {}
    }
    exit 22
}

Start-Sleep -Seconds 4
$sqlOK=Test-SqlExpress
$mongoOK=Test-Mongo
if(-not ($sqlOK -and $mongoOK)) {
    Show-Message 'Installation finished, but SPAS still cannot detect both database services. SPAS will continue in Offline File Storage Mode. You can install/start the databases later and restart SPAS to migrate the stored data.' 'SPAS - Offline Mode' ([System.Windows.MessageBoxButton]::OK) ([System.Windows.MessageBoxImage]::Information) | Out-Null
    exit 23
}

Write-Host '[OK] Required database services are installed and available.'
exit 0
