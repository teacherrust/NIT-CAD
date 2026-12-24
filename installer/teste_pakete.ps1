# Setup und MSI wirklich installieren, NIT-CAD starten (--selbsttest) und wieder entfernen.
# Nur für GitHub Actions: Das Skript installiert für alle Benutzer und räumt C:\Program Files\NIT-CAD auf.
#   pwsh installer/teste_pakete.ps1
$ErrorActionPreference = "Stop"
if (-not $env:GITHUB_ACTIONS) { throw "Nur für GitHub Actions gedacht (installiert Programme für alle Benutzer)." }
$ziel = Join-Path $env:ProgramFiles "NIT-CAD"
$exe = Join-Path $ziel "NIT-CAD.exe"
$setup = (Get-ChildItem dist -Filter "NIT-CAD-Setup-*.exe").FullName
$msi = (Get-ChildItem dist -Filter "NIT-CAD-*.msi").FullName
$start = Join-Path $env:ProgramData "Microsoft\Windows\Start Menu\Programs\NIT-CAD.lnk"
$desktop = Join-Path ([Environment]::GetFolderPath("CommonDesktopDirectory")) "NIT-CAD.lnk"

function Invoke-Programm([string]$datei, [string[]]$argumente, [int[]]$erlaubt = @(0)) {
    Write-Host "  $datei $argumente"
    $p = Start-Process -FilePath $datei -ArgumentList $argumente -Wait -PassThru
    if ($erlaubt -notcontains $p.ExitCode) { throw "$datei endete mit $($p.ExitCode)" }
}
function Assert-Wahr([bool]$ok, [string]$was) {
    if (-not $ok) { throw "Prüfung fehlgeschlagen: $was" }
    Write-Host "  ok: $was"
}
function Test-NitCad {
    $log = Join-Path $env:RUNNER_TEMP "selbsttest.txt"
    Remove-Item $log -ErrorAction SilentlyContinue
    $env:NITCAD_SELBSTTEST_LOG = $log
    $p = Start-Process -FilePath $exe -ArgumentList "--selbsttest" -Wait -PassThru
    if (Test-Path $log) { Get-Content $log -Encoding utf8 | ForEach-Object { Write-Host "    $_" } }
    Assert-Wahr ($p.ExitCode -eq 0) "Selbsttest der installierten NIT-CAD.exe"
}

Write-Host "=== MSI: installieren, starten, entfernen"
Invoke-Programm "msiexec.exe" @("/i", "`"$msi`"", "/qn", "/norestart", "DESKTOPICON=1", "/l*v", "msi-install.log")
Assert-Wahr (Test-Path $exe) "NIT-CAD.exe ist da"
Assert-Wahr (Test-Path (Join-Path $ziel "verteilung.txt")) "verteilung.txt ist da"
Assert-Wahr (Test-Path $start) "Eintrag im Startmenü"
Assert-Wahr (Test-Path $desktop) "Symbol auf dem Desktop"
$quelle = (Get-ChildItem dist/NIT-CAD -Recurse -File).Count
$da = (Get-ChildItem $ziel -Recurse -File).Count
Assert-Wahr ($da -eq $quelle + 1) "alle Dateien sind da ($da von $quelle und verteilung.txt)"
Test-NitCad
Set-Content (Join-Path $ziel "config.json") "{}"
Invoke-Programm "msiexec.exe" @("/x", "`"$msi`"", "/qn", "/norestart")
Assert-Wahr (-not (Test-Path $exe)) "NIT-CAD.exe ist weg"
Assert-Wahr (-not (Test-Path $start)) "Eintrag im Startmenü ist weg"
Assert-Wahr (-not (Test-Path $desktop)) "Symbol auf dem Desktop ist weg"
Assert-Wahr (Test-Path (Join-Path $ziel "config.json")) "Vorgaben der Schule bleiben liegen"
Remove-Item $ziel -Recurse -Force

Write-Host "=== Setup so, wie es das opsi-Paket aufruft"
Invoke-Programm $setup @("/SP-", "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/ALLUSERS", "/VERTEILT=1")
Assert-Wahr (Test-Path (Join-Path $ziel "verteilung.txt")) "verteilung.txt ist da"
Assert-Wahr (Test-Path $start) "Eintrag im Startmenü"
Test-NitCad
Write-Host "=== MSI darf nicht über die Setup-Version installieren"
Invoke-Programm "msiexec.exe" @("/i", "`"$msi`"", "/qn", "/norestart") @(1603)
Invoke-Programm (Join-Path $ziel "unins000.exe") @("/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART")
for ($i = 0; $i -lt 30 -and (Test-Path $exe); $i++) { Start-Sleep 1 }
Assert-Wahr (-not (Test-Path $exe)) "NIT-CAD.exe ist weg"
Assert-Wahr (-not (Test-Path (Join-Path $ziel "verteilung.txt"))) "verteilung.txt ist weg"
Write-Host "Alles in Ordnung."
