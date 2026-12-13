<#
Run on the KB PC INSIDE the closed network. Uses only files in offline\ (no internet).
It first reports what is already on this PC, then installs only what is missing:
  Python 3.12 64-bit   reused if present; else the bundled installer, for this user only
  Git                  reused if on PATH; else the bundled MinGit is unpacked into tools\mingit
  VC++ runtime         reused if present; else the bundled vc_redist.x64.exe (needs admin, asks)
  .venv                reused if it was made with Python 3.12 64-bit; else recreated
  devdocs              offline\devdocs (library docs for coding agents) stays where it is, next to the
                       install; nothing is copied (docs\DEVDOCS.md). Optional: a bundle without it installs.
It never changes PATH, other Python installs, file associations or user environment variables.

Usage:  powershell -ExecutionPolicy Bypass -File scripts\install.ps1 [-CheckOnly] [-Python C:\path\python.exe] [-SkipChecksums]
  -CheckOnly   print the report and the plan, change nothing
  -Python      use this python.exe (must be 64-bit 3.12)
  -SigningKey  minisign public key for a signed bundle (default config\bundle-signing.pub)
  -SkipSignature  do not check the signature of a signed bundle (not recommended)
  -RequireSignature  refuse a bundle without a valid signature. Also on by itself once the trusted
               public key config\bundle-signing.pub exists (signed bundles enforced, research I2).
Packages are installed from offline\requirements.lock with --require-hashes; bundled models are
checked against offline\models\manifest.json by intelkb itself at start (intelkb/models.py).

Route B, no bundle: install from mirrors INSIDE the network (only the code came in through Git).
Every download is checked against the SHA-256s in bundle-pins\ (committed by the build PC):
  -PipIndexUrl     inside PyPI mirror (e.g. https://nexus.internal/repository/pypi/simple): packages from
                   bundle-pins\requirements.lock with --require-hashes instead of offline\wheels
                   (wheels the build PC made itself come from bundle-pins\wheels)
  -PipTrustedHost  host name pip may reach without a valid TLS certificate (only if IT says so)
  -HfEndpoint      inside Hugging Face mirror: model files by repo and commit (bundle-pins\model-sources.json)
  -ModelMirror     plain file server with a copy of offline\models (URL = <base>/<path under offline\models>)
  -ToolsMirror     file server for the rest of offline\ (Python installer, MinGit, VC++ runtime, WinSW,
                   alias lists, osv database): <base>/<path under offline\> or <base>/<upstream file name>
Whatever cannot be fetched is listed at the end with what to bring instead.
#>
param([string]$PythonVersion = "3.12", [string]$Python = "", [switch]$SkipChecksums, [switch]$CheckOnly,
      [string]$SigningKey = "", [switch]$SkipSignature, [switch]$RequireSignature,
      [string]$PipIndexUrl = "", [string]$PipTrustedHost = "", [string]$HfEndpoint = "", [string]$ModelMirror = "",
      [string]$ToolsMirror = "")
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$off = Join-Path $root "offline"
Set-Location $root
# Transcript of everything printed (also after a crash or a closed window): logs\install-<time>.txt
$script:transcript = $null
try {
  $tdir = Join-Path $root "logs"
  New-Item -ItemType Directory -Force -Path $tdir | Out-Null
  $script:transcript = Join-Path $tdir ("install-" + (Get-Date -Format "yyyyMMdd-HHmmss") + ".txt")
  Start-Transcript -Path $script:transcript -Append | Out-Null
} catch { $script:transcript = $null }
$want = "$PythonVersion 64"
$nodot = $PythonVersion.Replace(".", "")
$changed = New-Object System.Collections.ArrayList
$reused = New-Object System.Collections.ArrayList
$bringList = New-Object System.Collections.ArrayList   # what the mirrors could not provide
$pins = Join-Path $root "bundle-pins"
$useMirrors = [bool]($PipIndexUrl -or $HfEndpoint -or $ModelMirror -or $ToolsMirror)
$lock = if (Test-Path "$off\requirements.lock") { "$off\requirements.lock" } elseif (Test-Path "$pins\requirements.lock") { "$pins\requirements.lock" } else { "" }

# Native commands do not stop the script on failure in Windows PowerShell 5.1: check exit codes.
# Stderr is shown as text (under "Stop", 5.1 would turn every stderr line into an error).
function Invoke-Native([string]$what, [scriptblock]$cmd, [switch]$NoThrow) {
  $eap = $ErrorActionPreference; $ErrorActionPreference = "Continue"
  try { $global:LASTEXITCODE = 0; & $cmd 2>&1 | ForEach-Object { "$_" } | Out-Host }
  finally { $ErrorActionPreference = $eap }
  if ($LASTEXITCODE -ne 0) {
    if ($NoThrow) { Write-Warning "$what returned exit code $LASTEXITCODE"; return $false }
    Write-Host "Failed command:$($cmd.ToString().TrimEnd())" -ForegroundColor Red
    throw "$what failed (exit code $LASTEXITCODE)."
  }
  return $true
}

$script:t0 = Get-Date
$script:phase = "report"
trap {
  Write-Host "`nINSTALL FAILED during [$($script:phase)]: $($_.Exception.Message)" -ForegroundColor Red
  Write-Host "Hints: checksum or hash errors -> copy offline\ again; Python errors -> pass -Python C:\path\python.exe;" -ForegroundColor Yellow
  Write-Host "       'requires a different Python' -> the bundle was built for another Python version." -ForegroundColor Yellow
  Write-Host "Run the same command again after fixing the cause; finished parts are reused." -ForegroundColor Yellow
  if ($script:transcript) { Write-Host "Full transcript: $($script:transcript)"; try { Stop-Transcript | Out-Null } catch { } }
  exit 1
}

# Run a native command quietly and return its trimmed output, or $null if it fails.
function Get-Output([scriptblock]$cmd) {
  $eap = $ErrorActionPreference; $ErrorActionPreference = "Continue"
  try { $global:LASTEXITCODE = 0; $o = & $cmd 2>$null } catch { $o = $null } finally { $ErrorActionPreference = $eap }
  if ($LASTEXITCODE -ne 0 -or $null -eq $o) { return $null }
  return (@($o) -join "`n").Trim()
}

# "3.12 64" for a python.exe, or $null if it does not run.
function Get-PyInfo([string]$exe) {
  if (-not $exe -or -not (Test-Path $exe)) { return $null }
  return Get-Output { & $exe -c "import sys,struct; print('%d.%d %d' % (sys.version_info[0], sys.version_info[1], struct.calcsize('P')*8))" }
}

function Find-Python {
  if ($Python) { if ((Get-PyInfo $Python) -eq $want) { return (Resolve-Path $Python).Path } else { return $null } }
  if (Get-Command py -ErrorAction SilentlyContinue) {
    $p = Get-Output { & py "-$PythonVersion-64" -c "import sys; print(sys.executable)" }
    if ($p -and (Get-PyInfo $p) -eq $want) { return $p }
  }
  foreach ($c in "$env:LOCALAPPDATA\Programs\Python\Python$nodot\python.exe", "$env:ProgramFiles\Python$nodot\python.exe") {
    if ((Get-PyInfo $c) -eq $want) { return $c }
  }
  foreach ($c in @(Get-Command python.exe -All -ErrorAction SilentlyContinue)) {
    if ($c.Source -notlike "*WindowsApps*" -and (Get-PyInfo $c.Source) -eq $want) { return $c.Source }
  }
  return $null
}

# VC++ 2015-2022 x64 runtime: registry first, then the DLLs themselves. Returns @{ok; detail}.
function Get-VcRuntime {
  foreach ($k in "HKLM:\SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64",
                 "HKLM:\SOFTWARE\WOW6432Node\Microsoft\VisualStudio\14.0\VC\Runtimes\x64") {
    $r = Get-ItemProperty -Path $k -ErrorAction SilentlyContinue
    if ($r -and $r.Installed -eq 1) {
      $ok = ($r.Major -gt 14) -or ($r.Major -eq 14 -and $r.Minor -ge 30)
      return @{ ok = $ok; detail = "registry $($r.Version)" + $(if ($ok) { "" } else { " (older than 14.30)" }) }
    }
  }
  $sys = if ([Environment]::Is64BitProcess) { "$env:WINDIR\System32" } else { "$env:WINDIR\Sysnative" }
  $dlls = "msvcp140.dll", "vcruntime140.dll", "vcruntime140_1.dll"
  $found = @($dlls | Where-Object { Test-Path (Join-Path $sys $_) })
  if ($found.Count -eq $dlls.Count) {
    $v = (Get-Item (Join-Path $sys "msvcp140.dll")).VersionInfo
    $ok = ($v.FileMajorPart -gt 14) -or ($v.FileMajorPart -eq 14 -and $v.FileMinorPart -ge 30)
    return @{ ok = $ok; detail = "DLLs present, msvcp140 $($v.FileVersion)" }
  }
  return @{ ok = $false; detail = "not found (missing: $(($dlls | Where-Object { $found -notcontains $_ }) -join ', '))" }
}

function Get-GitInfo {
  $g = Get-Command git -ErrorAction SilentlyContinue
  if ($g) {
    $v = Get-Output { & git --version }
    $m = [regex]::Match("$v", '(\d+)\.(\d+)')
    $old = $m.Success -and ([int]$m.Groups[1].Value -lt 2 -or ([int]$m.Groups[1].Value -eq 2 -and [int]$m.Groups[2].Value -lt 30))
    return @{ where = "path"; exe = $g.Source; version = "$v"; old = $old }
  }
  $mg = Join-Path $root "tools\mingit\cmd\git.exe"
  if (Test-Path $mg) { return @{ where = "mingit"; exe = $mg; version = (Get-Output { & $mg --version }); old = $false } }
  return $null
}

$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
           [Security.Principal.WindowsBuiltInRole]::Administrator)

# ---------------------------------------------------------------- report
Write-Host "=== What is on this PC ==="
$os = Get-CimInstance Win32_OperatingSystem -ErrorAction SilentlyContinue
Write-Host ("OS:            {0} {1} (build {2}), 64-bit: {3}" -f $os.Caption, $os.OSArchitecture, $os.BuildNumber, [Environment]::Is64BitOperatingSystem)
Write-Host "Admin rights:  $isAdmin"
Write-Host "Pythons:"
if (Get-Command py -ErrorAction SilentlyContinue) {
  $l = Get-Output { & py -0p }
  if ($l) { $l -split "`n" | ForEach-Object { Write-Host "  py launcher: $($_.Trim())" } } else { Write-Host "  py launcher present, lists nothing" }
} else { Write-Host "  py launcher: not installed" }
foreach ($c in @(Get-Command python.exe -All -ErrorAction SilentlyContinue)) {
  if ($c.Source -like "*WindowsApps*") { Write-Host "  PATH: $($c.Source) (Microsoft Store alias, ignored)"; continue }
  $i = Get-PyInfo $c.Source
  Write-Host "  PATH: $($c.Source) -> $(if ($i) { "$i-bit" } else { 'does not run' })"
}
foreach ($c in "$env:LOCALAPPDATA\Programs\Python\Python$nodot\python.exe", "$env:ProgramFiles\Python$nodot\python.exe") {
  if (Test-Path $c) { Write-Host "  $c -> $(Get-PyInfo $c)-bit" }
}
$pyExe = Find-Python
Write-Host "  => 64-bit Python ${PythonVersion}: $(if ($pyExe) { $pyExe } else { 'none' })"
$git = Get-GitInfo
Write-Host ("Git:           {0}" -f $(if ($git) { "$($git.version) at $($git.exe)" + $(if ($git.old) { " (older than 2.30)" } else { "" }) } else { "not found" }))
$vcr = Get-VcRuntime
Write-Host ("VC++ runtime:  {0}" -f $vcr.detail)
$venvPy = Join-Path $root ".venv\Scripts\python.exe"
$venvInfo = Get-PyInfo $venvPy
Write-Host ("Existing .venv: {0}" -f $(if (Test-Path ".venv") { if ($venvInfo) { "Python $venvInfo-bit" } else { "present but broken" } } else { "none" }))
Write-Host ("settings.toml: {0}" -f $(if (Test-Path "config\settings.toml") { "present (kept as is)" } else { "none (will be created from the example)" }))
foreach ($n in "HF_HUB_OFFLINE", "PYTHONUTF8") {
  $v = [Environment]::GetEnvironmentVariable($n, "User")
  if ($v) { Write-Host "User env var:  $n=$v (set earlier; left as is, no longer needed)" }
}
Write-Host ("Bundle:        {0}" -f $(if (Test-Path "$off\versions.txt") { ((Get-Content "$off\versions.txt") -join "; ") } elseif (Test-Path "$off\wheels") { "offline\ present (no versions.txt)" } elseif ($useMirrors) { "no offline\ bundle: installing from inside mirrors (route B)" } else { "offline\ MISSING" }))

# ---------------------------------------------------------------- tools from the inside file mirror (route B)
# bundle-pins\tools-manifest.json lists every file of offline\ other than wheels and models, with its SHA-256.
$toolList = @()
if ($ToolsMirror) {
  if (-not (Test-Path "$pins\tools-manifest.json")) { throw "-ToolsMirror needs bundle-pins\tools-manifest.json (commit bundle-pins\ on the build PC after a build)." }
  $toolList = @((Get-Content "$pins\tools-manifest.json" -Raw | ConvertFrom-Json).tools)
}
function Test-ToolNeeded($t) {
  switch ($t.path) {
    "python-installer.exe" { return (-not $pyExe) }
    "mingit.zip"           { return (-not $git) }
    "vc_redist.x64.exe"    { return (-not $vcr.ok) }
    default                { return $true }
  }
}
function Get-FromToolsMirror($t) {
  $dest = Join-Path $off ($t.path.Replace("/", "\"))
  if ((Test-Path $dest) -and (Get-FileHash $dest -Algorithm SHA256).Hash.ToLower() -eq $t.sha256) { return "" }
  New-Item -ItemType Directory -Force -Path (Split-Path -Parent $dest) | Out-Null
  $urls = @("$($ToolsMirror.TrimEnd('/'))/$($t.path)")
  if ($t.upstream_name) { $urls += "$($ToolsMirror.TrimEnd('/'))/$($t.upstream_name)" }
  $why = ""
  foreach ($u in $urls) {
    $tmpF = "$dest.download"
    try {
      Invoke-WebRequest -Uri $u -OutFile $tmpF -UseBasicParsing
      $h = (Get-FileHash $tmpF -Algorithm SHA256).Hash.ToLower()
      if ($h -eq $t.sha256) { Move-Item $tmpF $dest -Force; return "" }
      $why = "SHA-256 differs at $u"
    } catch { $why = "$u : $($_.Exception.Message)" }
    if (Test-Path $tmpF) { Remove-Item $tmpF -Force }
  }
  return $why
}
if ($ToolsMirror -and -not $CheckOnly) {
  Write-Host "`nFetching missing bundle files from $ToolsMirror (SHA-256 checked) ..."
  $ProgressPreference = "SilentlyContinue"   # Invoke-WebRequest is very slow in 5.1 with the progress bar
  foreach ($t in $toolList) {
    if (-not (Test-ToolNeeded $t)) { continue }
    $why = Get-FromToolsMirror $t
    if ($why) {
      $req = if ($t.needed_when -and $t.needed_when -ne "optional") { "needed: $($t.needed_when)" } else { "optional" }
      [void]$bringList.Add(("offline\{0} ({1:N1} MB, {2}) - {3}" -f $t.path.Replace("/", "\"), ($t.size / 1MB), $req, $why))
    }
  }
  Write-Host "  done ($($toolList.Count) files listed, $($bringList.Count) not fetched)"
  foreach ($b in $bringList) { Write-Host "  NOT FETCHED, bring instead: $b" -ForegroundColor Yellow }
}
# In -CheckOnly, a file the tools mirror lists counts as available.
function Test-Have([string]$rel) {
  if (Test-Path (Join-Path $off $rel)) { return $true }
  return [bool]($CheckOnly -and @($toolList | Where-Object { $_.path -eq $rel.Replace("\", "/") }).Count)
}

# ---------------------------------------------------------------- plan
Write-Host "`n=== Plan ==="
$plan = @()
if (-not [Environment]::Is64BitOperatingSystem) { $plan += "STOP: 64-bit Windows is required." }
if ($pyExe) { $plan += "Python:  already present, will use $pyExe" }
elseif (Test-Have "python-installer.exe") { $plan += "Python:  missing, will install offline\python-installer.exe for this user into $env:LOCALAPPDATA\Programs\Python\Python$nodot (PATH unchanged)" }
else { $plan += "STOP: no 64-bit Python $PythonVersion and offline\python-installer.exe is missing." }
if ($git) { $plan += "Git:     already present, will use $($git.exe)" }
elseif (Test-Have "mingit.zip") { $plan += "Git:     missing, will unpack offline\mingit.zip into tools\mingit (PATH unchanged)" }
else { $plan += "STOP: no Git and offline\mingit.zip is missing." }
if ($vcr.ok) { $plan += "VC++:    already present ($($vcr.detail))" }
elseif (Test-Have "vc_redist.x64.exe") { $plan += "VC++:    missing, will run offline\vc_redist.x64.exe" + $(if ($isAdmin) { "" } else { " (Windows will ask for admin approval)" }) }
else { $plan += "WARN: VC++ runtime missing and offline\vc_redist.x64.exe not in the bundle; the embedding model may not load." }
if ($venvInfo -eq $want) { $plan += ".venv:   already present (Python $venvInfo-bit), will update packages from offline\wheels" }
elseif (Test-Path ".venv") { $plan += ".venv:   made with $(if ($venvInfo) { "Python $venvInfo-bit" } else { 'a Python that no longer runs' }), will recreate it with Python $PythonVersion" }
else { $plan += ".venv:   missing, will create it" }
if ($PipIndexUrl) {
  if ($lock) { $plan += "Packages: from the inside index $PipIndexUrl, hash-checked against $(Split-Path -Leaf (Split-Path -Parent $lock))\requirements.lock" }
  else { $plan += "STOP: -PipIndexUrl needs bundle-pins\requirements.lock (commit bundle-pins\ on the build PC after a build)." }
} elseif (Test-Path "$off\wheels") { $plan += "Packages: install intelkb and dependencies from offline\wheels only" }
else { $plan += "STOP: offline\wheels not found. Bring the bundle (route A) or pass -PipIndexUrl (route B)." }
if ($HfEndpoint -or $ModelMirror) {
  if (Test-Path "$pins\models-manifest.json") { $plan += "Models:  download missing files from $(@($ModelMirror, $HfEndpoint | Where-Object { $_ }) -join ' then '), checked against bundle-pins\models-manifest.json" }
  else { $plan += "STOP: -HfEndpoint / -ModelMirror need bundle-pins\models-manifest.json (commit bundle-pins\ on the build PC)." }
} elseif (-not (Test-Path "$off\models\manifest.json")) { $plan += "WARN: no offline\models\manifest.json: bring offline\models (route A) or pass -HfEndpoint / -ModelMirror (route B)." }
$plan += $(if (Test-Path "config\settings.toml") { "Settings: config\settings.toml kept as is" } else { "Settings: will create config\settings.toml from the example" })
$plan += $(if (Test-Path "$off\devdocs\README.md") { "Dev docs: offline\devdocs kept in place for coding agents (search: scripts\devdocs_search.py)" } else { "Dev docs: not in this bundle (optional; docs\DEVDOCS.md)" })
$plan | ForEach-Object { Write-Host "  $_" }

if ($CheckOnly) { Write-Host "`n-CheckOnly: nothing was changed."; exit 0 }
if ($plan | Where-Object { $_ -like "STOP:*" }) { throw "Cannot continue; see STOP lines above." }

# ---------------------------------------------------------------- act
$script:phase = "bundle checks"
if (-not $PipIndexUrl -and -not (Test-Path "$off\wheels")) { throw "offline\wheels not found. Build the bundle first (scripts\build_offline.ps1), or pass -PipIndexUrl." }
if (-not $SkipChecksums -and (Test-Path "$off\checksums.txt")) {
  Write-Host "`nVerifying checksums (about 2.5 GB, 1-3 minutes) ..."
  $bad = 0
  foreach ($line in Get-Content "$off\checksums.txt") {
    if (-not $line.Trim()) { continue }
    $hash, $rel = $line -split "  ", 2
    $p = Join-Path $root $rel
    if (-not (Test-Path $p) -or (Get-FileHash $p -Algorithm SHA256).Hash.ToLower() -ne $hash.Trim([char]0xFEFF).Trim()) { Write-Warning "Mismatch: $rel"; $bad++ }
  }
  if ($bad) { throw "$bad files failed the checksum. Copy offline\ again." }
  Write-Host "Checksums OK."
}
# Signature: only when the bundle was signed (build_offline.ps1 -MinisignKey). The PUBLIC key must
# come from a trusted place inside (config\bundle-signing.pub, committed in the KB repo), not from the bundle.
$sigFile = "$off\checksums.txt.minisig"
if (Test-Path $sigFile) {
  $pub = if ($SigningKey) { $SigningKey } else { Join-Path $root "config\bundle-signing.pub" }
  $ms = Get-Command minisign.exe -ErrorAction SilentlyContinue
  $msExe = if ($ms) { $ms.Source } elseif (Test-Path (Join-Path $root "tools\minisign.exe")) { Join-Path $root "tools\minisign.exe" } else { $null }
  if ($SkipSignature) { Write-Warning "Bundle is signed but -SkipSignature was given: signature NOT checked." }
  elseif (-not (Test-Path $pub)) { throw "Bundle is signed but the public key $pub is missing. Put the trusted public key there, or rerun with -SkipSignature." }
  elseif (-not $msExe) { throw "Bundle is signed but minisign.exe was not found (PATH or tools\minisign.exe). Install it, or rerun with -SkipSignature." }
  else {
    Invoke-Native "minisign signature check" { & $msExe -V -p $pub -m "$off\checksums.txt" } | Out-Null
    Write-Host "Signature OK ($pub)."
    [void]$reused.Add("bundle signature verified with $pub")
  }
} else {
  $trusted = if ($SigningKey) { $SigningKey } else { Join-Path $root "config\bundle-signing.pub" }
  if (($RequireSignature -or (Test-Path $trusted)) -and -not $SkipSignature) {
    throw "Bundle is NOT signed but a signature is required (-RequireSignature or $trusted exists). Use a signed bundle (build_offline.ps1 -MinisignKey)."
  }
  Write-Host "Bundle is not signed (no offline\checksums.txt.minisig); checksums only."
}
# Python
$script:phase = "Python"
if ($pyExe) { [void]$reused.Add("Python $want at $pyExe") }
else {
  $target = "$env:LOCALAPPDATA\Programs\Python\Python$nodot"
  Write-Host "`nInstalling Python $PythonVersion for this user into $target (PATH, associations and launcher unchanged) ..."
  $instArgs = "/quiet InstallAllUsers=0 PrependPath=0 AssociateFiles=0 Shortcuts=0 Include_launcher=0 " +
              "Include_test=0 Include_doc=0 Include_tcltk=0 `"TargetDir=$target`""
  $p = Start-Process -FilePath "$off\python-installer.exe" -ArgumentList $instArgs -Wait -PassThru
  if ($p.ExitCode -ne 0) { throw "Python installer failed (exit code $($p.ExitCode))." }
  $pyExe = "$target\python.exe"
  if ((Get-PyInfo $pyExe) -ne $want) { throw "Python was installed but $pyExe does not run as 64-bit $PythonVersion." }
  if (-not (Test-Path "$target\pythonw.exe")) { Write-Warning "pythonw.exe is missing in $target; scheduled tasks need it." }
  [void]$changed.Add("Python $want installed for this user at $pyExe")
}

# Offline vulnerability scan, if the bundle carries osv-scanner (warning only: never stops the install).
# It reads the pinned packages without re-resolving them, runs with a timeout, and writes its full output to
# offline\security\osv-report-install.txt.
$script:phase = "vulnerability scan (warning only)"
$osv = Join-Path $off "security\osv"
$pinsTxt = if (Test-Path "$off\requirements.pins.txt") { "$off\requirements.pins.txt" } else { "$pins\requirements.pins.txt" }
if ((Test-Path "$osv\osv-scanner.exe") -and (Test-Path $pinsTxt)) {
  Write-Host "`nOffline vulnerability scan (osv-scanner, database from the build date; at most 5 minutes) ..."
  $sbomArg = @(); if (Test-Path "$off\security\sbom.cdx.json") { $sbomArg = @("--sbom", "$off\security\sbom.cdx.json") }
  try {
    [void](Invoke-Native "osv-scanner" {
      & $pyExe "$root\scripts\security_scan.py" osv --exe "$osv\osv-scanner.exe" --cache $osv --lock $pinsTxt @sbomArg --report "$off\security\osv-report-install.txt" --timeout 300 } -NoThrow)
  } catch { Write-Warning "Vulnerability scan skipped: $($_.Exception.Message)" }
}
if (Test-Path "$off\security\pip-audit.txt") { Write-Host "`nVulnerability audit from the build PC (offline\security\pip-audit.txt):"; Get-Content "$off\security\pip-audit.txt" | Select-Object -First 1 | ForEach-Object { Write-Host "  $_" } }

# Git
$script:phase = "Git"
if ($git) {
  [void]$reused.Add("Git $($git.version) at $($git.exe)")
  if ($git.old) { Write-Warning "Git is older than 2.30; consider updating it." }
} else {
  $dest = Join-Path $root "tools\mingit"
  Write-Host "`nUnpacking MinGit into $dest (PATH unchanged; intelkb finds it there) ..."
  New-Item -ItemType Directory -Force -Path $dest | Out-Null
  Expand-Archive -Path "$off\mingit.zip" -DestinationPath $dest -Force
  if (-not (Test-Path "$dest\cmd\git.exe")) { throw "MinGit unpacked but $dest\cmd\git.exe is missing." }
  [void]$changed.Add("MinGit unpacked to $dest")
}
# Make Git usable for the rest of this script (process only).
$gitDir = Join-Path $root "tools\mingit\cmd"
if (-not (Get-Command git -ErrorAction SilentlyContinue) -and (Test-Path "$gitDir\git.exe")) { $env:Path = "$gitDir;$env:Path" }

# VC++ runtime
$script:phase = "VC++ runtime"
if ($vcr.ok) { [void]$reused.Add("VC++ runtime ($($vcr.detail))") }
elseif (Test-Path "$off\vc_redist.x64.exe") {
  Write-Host "`nInstalling the Microsoft Visual C++ runtime ..."
  $sp = @{ FilePath = "$off\vc_redist.x64.exe"; ArgumentList = "/install /quiet /norestart"; Wait = $true; PassThru = $true }
  if (-not $isAdmin) { Write-Host "  This needs admin rights: please approve the Windows prompt."; $sp.Verb = "RunAs" }
  try {
    $p = Start-Process @sp
    switch ($p.ExitCode) {
      0       { [void]$changed.Add("VC++ runtime installed") }
      1638    { [void]$reused.Add("VC++ runtime (a newer version was already installed)") }
      3010    { [void]$changed.Add("VC++ runtime installed (restart Windows when convenient)"); Write-Warning "Restart Windows when convenient to finish the VC++ install." }
      default { Write-Warning "vc_redist.x64.exe returned exit code $($p.ExitCode); the embedding model may not load." }
    }
  } catch {
    Write-Warning "VC++ runtime not installed ($($_.Exception.Message)). Ask an admin to run offline\vc_redist.x64.exe /install /quiet /norestart."
  }
}

# .venv
$script:phase = "Python packages (.venv)"
$vpy = Join-Path $root ".venv\Scripts\python.exe"
if ($venvInfo -eq $want) { [void]$reused.Add(".venv (Python $venvInfo-bit), packages updated") }
else {
  if (Test-Path ".venv") {
    Write-Host "`nThe existing .venv was made with $(if ($venvInfo) { "Python $venvInfo-bit" } else { 'a Python that no longer runs' }); recreating it ..."
    Remove-Item ".venv" -Recurse -Force
  } else { Write-Host "`nCreating virtual environment .venv ..." }
  Invoke-Native "create .venv with $pyExe" { & $pyExe -m venv .venv } | Out-Null
  [void]$changed.Add(".venv created with $pyExe")
}
if ($PipIndexUrl) {
  # Route B: the same hash lock, packages from the inside index. pip refuses any file whose SHA-256
  # differs from the build; wheels the build PC made itself come from bundle-pins\wheels.
  $pipArgs = @("-m", "pip", "install", "--disable-pip-version-check", "--index-url", $PipIndexUrl, "--require-hashes", "-r", $lock)
  if ($PipTrustedHost) { $pipArgs += @("--trusted-host", $PipTrustedHost) }
  if (Test-Path "$pins\wheels") { $pipArgs += @("--find-links", "$pins\wheels") }
  Write-Host "`nInstalling packages from $PipIndexUrl (hash-checked against $lock; 3-15 minutes) ..."
  try { Invoke-Native "install dependencies from the inside index (hash-checked)" { & $vpy @pipArgs } | Out-Null }
  catch {
    Write-Host "A package is missing from the index, or its file differs from the build PC's." -ForegroundColor Yellow
    Write-Host "Look at the last pip lines above. Wheels the build PC made itself: bundle-pins\local-wheels.txt." -ForegroundColor Yellow
    Write-Host "Bring instead: offline\wheels and offline\requirements.lock from a bundle (route A), or ask IT to add the package." -ForegroundColor Yellow
    throw
  }
  Invoke-Native "install intelkb itself" {
    & $vpy -m pip install --disable-pip-version-check --no-index --no-deps --no-build-isolation -e . } | Out-Null
  [void]$changed.Add("packages installed from $PipIndexUrl (hash-checked against $lock)")
} elseif (Test-Path "$off\requirements.lock") {
  # Every package pinned with its SHA-256: pip refuses any file that differs from the build.
  Write-Host "`nInstalling packages from offline\wheels (hash-checked; 3-10 minutes, torch and docling are large) ..."
  Invoke-Native "install dependencies (hash-checked)" {
    & $vpy -m pip install --disable-pip-version-check --no-index --find-links "$off\wheels" --require-hashes -r "$off\requirements.lock" } | Out-Null
  Invoke-Native "install intelkb itself" {
    & $vpy -m pip install --disable-pip-version-check --no-index --no-deps --no-build-isolation -e . } | Out-Null
  [void]$changed.Add("packages installed from offline\requirements.lock (hash-checked)")
} else {
  Write-Warning "offline\requirements.lock not found (old bundle?): installing without hash checks."
  Invoke-Native "upgrade pip/setuptools" {
    & $vpy -m pip install --disable-pip-version-check -q --no-index --find-links "$off\wheels" --upgrade pip setuptools wheel } | Out-Null
  Invoke-Native "install intelkb and dependencies" {
    & $vpy -m pip install --disable-pip-version-check --no-index --find-links "$off\wheels" -e ".[dev,models]" } | Out-Null
}

# Models from inside mirrors (route B): scripts\fetch_models.py, standard library only, checked against
# bundle-pins\models-manifest.json; files it cannot fetch are listed with what to bring instead.
if ($HfEndpoint -or $ModelMirror) {
  $script:phase = "models from inside mirrors"
  $fmArgs = @("$root\scripts\fetch_models.py", "$off\models", "--from-pins", $pins)
  if ($ModelMirror) { $fmArgs += @("--mirror", $ModelMirror) }
  if ($HfEndpoint) { $fmArgs += @("--hf-endpoint", $HfEndpoint) }
  Write-Host "`nDownloading model files from the inside mirror (about 2 GB, SHA-256 checked) ..."
  $okModels = Invoke-Native "model download from inside mirrors" { & $vpy @fmArgs } -NoThrow
  if ($okModels) { [void]$changed.Add("models fetched into offline\models (SHA-256 checked)") }
  else { [void]$bringList.Add("model files listed above by fetch_models.py: copy them into offline\models from a bundle (route A) or put them on -ModelMirror. intelkb refuses to start until they are there.") }
}

if (-not (Test-Path "config\settings.toml")) {
  Copy-Item "config\settings.example.toml" "config\settings.toml"
  [void]$changed.Add("config\settings.toml created from the example")
  Write-Host "Created config\settings.toml - edit endpoints, KB list and env var names, then run doctor."
} else { [void]$reused.Add("config\settings.toml (kept as is)") }

# Developer docs for coding agents: used in place from offline\devdocs (release.ps1 copies offline\ with each release).
if (Test-Path "$off\devdocs\README.md") { [void]$reused.Add("offline\devdocs: library docs for coding agents (docs\DEVDOCS.md)") }
else { Write-Warning "offline\devdocs is not in this bundle (optional): coding agents here will have no offline library docs." }

# Summary (also written to logs\install-summary.txt for the self-test).
$summary = @("Changed:") + @($changed | ForEach-Object { "  + $_" }) + @("Already present, reused:") + @($reused | ForEach-Object { "  = $_" })
if ($bringList.Count -gt 0) { $summary += @("Could not fetch from the inside mirrors; bring these instead (from a bundle, route A):") + @($bringList | ForEach-Object { "  ! $_" }) }
New-Item -ItemType Directory -Force -Path (Join-Path $root "logs") | Out-Null
$summary | Set-Content -Encoding ascii (Join-Path $root "logs\install-summary.txt")
Write-Host "`n=== Install summary ==="
$summary | ForEach-Object { Write-Host $_ }
Write-Host "Nothing else on this PC was changed (no PATH, user environment or other Python changes)."
Write-Host ("Install took {0:mm\:ss}." -f ((Get-Date) - $script:t0))
$script:phase = "init and doctor"

# init/doctor: in-process HF_HUB_OFFLINE / PYTHONUTF8 / MinGit are set by intelkb itself.
$intelkb = Join-Path $root ".venv\Scripts\intelkb.exe"
Write-Host "`nRunning init and doctor with config\settings.toml."
Write-Host "Until the settings point at your Git server, GLM and other endpoints, FAIL lines here are expected."
$i = Invoke-Native "intelkb init --all" { & $intelkb init --all } -NoThrow
$d = Invoke-Native "intelkb doctor --all" { & $intelkb doctor --all } -NoThrow
if (-not ($i -and $d)) { Write-Host "`nFix config\settings.toml, then run: .\.venv\Scripts\intelkb doctor --all" }
Write-Host "`nNext: scripts\register_tasks.ps1 (server at logon, nightly run, poll every 5 minutes)."
if ($script:transcript) { try { Stop-Transcript | Out-Null } catch { } }
exit 0
