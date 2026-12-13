<#
Run on a Windows PC WITH internet access. Produces offline\ with everything the closed
network needs, so the KB PC needs nothing but 64-bit Windows 10/11:
  wheels\                 Python packages for Windows + Python 3.12 (built with pip wheel on this PC)
  requirements.lock        every wheel pinned with its SHA-256 (install.ps1 uses --require-hashes)
  requirements.pins.txt    the same pins without hashes (for scanners)
  models\                 bundled models + models\manifest.json (sizes and SHA-256, checked at start):
                             fastembed MiniLM (fallback embeddings), bge-m3\ (Xenova/bge-m3, int8 ONNX),
                             docling\ (layout + table models), hhem\ (HHEM-2.1-Open claim checker),
                             reranker\ (bge-reranker-v2-m3 int8 ONNX, unless -SkipReranker)
  python-installer.exe     Python 3.12 (installed only if the KB PC has no 64-bit 3.12)
  mingit.zip               Git for Windows, portable (used only if the KB PC has no Git)
  vc_redist.x64.exe        Microsoft Visual C++ runtime (installed only if missing)
  tools\WinSW-x64.exe      WinSW 2.12.0 (MIT), pinned by SHA-256: optional Windows service (scripts\service.ps1)
  alias_lists\            standard name lists (Wikidata, GeoNames, ISO/CLDR) as alias tables + manifest.json;
                           all OFF until named in [names] alias_tables (scripts\fetch_alias_lists.py, docs\NAMES.md)
  devdocs\                library docs for coding agents inside (optional; docs\DEVDOCS.md): API reference of the
                           installed packages, upstream docs at the same versions, Python docs, README.md, manifest.json
  security\               sbom.cdx.json (CycloneDX), pip-audit.json, osv\ (offline scanner, if available)
  manifest.json, versions.txt, checksums.txt (+ checksums.txt.minisig when signed)
  completeness.txt        the final completeness check (scripts\bundle_check.py): every item, its size, PASS/FAIL;
                           the build fails if a required item is missing
Also writes bundle-pins\ in the repo (scripts\bundle_pins.py; commit it): the hash lock, the model and tools
manifests and wheels not on PyPI, so the KB PC can install from inside mirrors instead (install.ps1 -PipIndexUrl).
To carry the bundle in through Git: scripts\bundle_to_git.ps1 (see INSTALL.md, "Two ways in").

Usage:  powershell -ExecutionPolicy Bypass -File scripts\build_offline.ps1 [-Python C:\path\python.exe]
  -Python        use this python.exe (must be 64-bit 3.12). Default: find one; if there is none,
                 the downloaded Python installer is installed for this user (PATH is not changed).
  -MinGitUrl     download MinGit from this URL instead of the latest git-for-windows release
  -KeepWheels    do not empty offline\wheels first (faster re-runs; stale versions make the lock fail)
  -SkipModels    keep offline\models as it is (only the manifest is rewritten)
  -OnlyModels    redo only the model downloads, the model manifest and the checksums (needs an
                 earlier full build: offline\wheels and offline\requirements.lock)
  -SkipSecurity  skip the SBOM, pip-audit and osv-scanner steps
  -SkipReranker  leave out the re-ranker model (~0.6 GB; [search] rerank is off by default)
  -SkipAliasLists  do not download the standard name lists (offline\alias_lists is kept as it is)
  -SkipDevDocs   do not build offline\devdocs (kept as it is; optional, a failure there only warns)
  -DevDocsArgs   extra arguments for scripts\build_devdocs.py, e.g. "--no-github --total-mb 80"
  -AliasListArgs extra arguments for scripts\fetch_alias_lists.py, e.g. "--min-population 100000"
  -MinisignKey   path of a minisign secret key: signs checksums.txt (needs minisign.exe on PATH)
#>
param([string]$PythonVersion = "3.12",
      [string]$Python = "",
      [string]$Model = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
      [string]$PythonInstallerUrl = "https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe",
      [string]$MinGitUrl = "",
      [string]$VcRedistUrl = "https://aka.ms/vs/17/release/vc_redist.x64.exe",
      [string]$DoclingModels = "layout tableformer",
      [string]$OsvScannerVersion = "",
      [string]$OsvScannerSha256 = "",
      [string]$OsvScannerUrl = "",
      [string]$OsvPypiDbUrl = "https://osv-vulnerabilities.storage.googleapis.com/PyPI/all.zip",
      [string]$MinisignKey = "",
      [string]$WinSWUrl = "https://github.com/winsw/winsw/releases/download/v2.12.0/WinSW-x64.exe",
      [string]$WinSWSha256 = "05b82d46ad331cc16bdc00de5c6332c1ef818df8ceefcd49c726553209b3a0da",
      [string]$AliasListArgs = "",
      [string]$DevDocsArgs = "",
      [switch]$KeepWheels, [switch]$SkipModels, [switch]$OnlyModels, [switch]$SkipSecurity, [switch]$SkipReranker,
      [switch]$SkipAliasLists, [switch]$SkipDevDocs,
      [int]$MinFreeGB = 6)

# Keep the PC awake while this script runs (the lock screen must not let Windows sleep mid-build or
# mid-test). Uses SetThreadExecutionState: no setting is changed, and Windows may sleep again once
# this window closes. Also warns when sleep on AC power is on (Settings > Power: "Never").
try {
  Add-Type -Namespace IntelKb -Name Power -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint esFlags);' -ErrorAction Stop
  [void][IntelKb.Power]::SetThreadExecutionState([uint32]2147483649)   # ES_CONTINUOUS | ES_SYSTEM_REQUIRED
  Write-Host "Keeping this PC awake while the script runs (sleep returns to normal afterwards)."
} catch { Write-Warning "Could not ask Windows to stay awake: $($_.Exception.Message)" }
try {
  $pq = (& powercfg /query SCHEME_CURRENT SUB_SLEEP STANDBYIDLE 2>$null) -join "`n"
  if ($LASTEXITCODE -eq 0 -and $pq -match 'Current AC Power Setting Index:\s*0x([0-9a-fA-F]+)') {
    if ([Convert]::ToInt64($Matches[1], 16) -gt 0) {
      Write-Warning "This PC sleeps on AC power after $([Convert]::ToInt64($Matches[1], 16) / 60) minutes. Scheduled tasks and remote checks stop while it sleeps. To keep it on: Settings > System > Power > Never (or: powercfg /change standby-timeout-ac 0)."
    }
  }
} catch { }

$ErrorActionPreference = "Stop"
$env:PYTHONUTF8 = "1"
$root = Split-Path -Parent $PSScriptRoot
$off = Join-Path $root "offline"
New-Item -ItemType Directory -Force -Path "$off\wheels", "$off\models", "$off\security" | Out-Null
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$ProgressPreference = "SilentlyContinue"   # Invoke-WebRequest is very slow in 5.1 with the progress bar
if ($SkipModels -and $OnlyModels) { throw "-SkipModels and -OnlyModels cannot be used together." }
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
# UTF-8 without a byte-order mark (Set-Content -Encoding utf8 in 5.1 writes one; Python's json does not accept it).
function Write-Utf8([string]$path, [string[]]$lines) { [IO.File]::WriteAllLines($path, $lines, $utf8NoBom) }

# Progress: "[n/11] title" with the time since the start; on failure the step name and a hint are printed.
$script:t0 = Get-Date
$script:stepName = "start"
$script:stepHint = ""
function Step([string]$n, [string]$title, [string]$hint = "") {
  $script:stepName = "$n $title"; $script:stepHint = $hint
  $el = (Get-Date) - $script:t0
  Write-Host ("`n[{0}/11] {1}   (elapsed {2:mm\:ss})" -f $n, $title, $el) -ForegroundColor Cyan
}
trap {
  Write-Host "`nBUILD FAILED in step [$($script:stepName)]: $($_.Exception.Message)" -ForegroundColor Red
  if ($script:stepHint) { Write-Host "Hint: $($script:stepHint)" -ForegroundColor Yellow }
  Write-Host "Fix the cause and run the same command again: finished downloads are reused." -ForegroundColor Yellow
  exit 1
}

# Free space: wheels (~1 GB), models (~1.5 GB), installers, plus pip's cache and the build venvs in %TEMP%.
foreach ($pathToCheck in @($root, $env:TEMP)) {
  $drv = (Get-Item $pathToCheck).PSDrive
  if ($drv -and $null -ne $drv.Free) {
    $freeGB = [math]::Round($drv.Free / 1GB, 1)
    if ($freeGB -lt $MinFreeGB) { throw "Only $freeGB GB free on $($drv.Name): ($pathToCheck); the build needs about $MinFreeGB GB. Free some space or pass -MinFreeGB." }
    Write-Host "Free space on $($drv.Name): $freeGB GB (OK)"
  }
}
if (-not $OnlyModels) { Write-Host "First full build: expect 20-60 minutes and about 3 GB of downloads (later runs reuse finished downloads)." }

# Native commands do not stop the script on failure in Windows PowerShell 5.1: check exit codes.
# Stderr is shown as text (under "Stop", 5.1 would turn every stderr line, e.g. a pip warning, into an error).
# -NoThrow: warn and return $false instead (used for the optional security steps).
function Invoke-Native([string]$what, [switch]$NoThrow, [scriptblock]$cmd) {
  $eap = $ErrorActionPreference; $ErrorActionPreference = "Continue"
  try { $global:LASTEXITCODE = 0; & $cmd 2>&1 | ForEach-Object { "$_" } | Out-Host }
  catch { if (-not $NoThrow) { throw }; Write-Warning "$what failed: $($_.Exception.Message)"; return $false }
  finally { $ErrorActionPreference = $eap }
  if ($LASTEXITCODE -ne 0) {
    if ($NoThrow) { Write-Warning "$what returned exit code $LASTEXITCODE (continuing)"; return $false }
    Write-Host "Failed command:$($cmd.ToString().TrimEnd())" -ForegroundColor Red
    throw "$what failed (exit code $LASTEXITCODE)."
  }
  if ($NoThrow) { return $true }
}

# Download with 3 tries; a partial file is deleted on failure.
function Get-File([string]$what, [string]$url, [string]$dest) {
  foreach ($try in 1..3) {
    try {
      Invoke-WebRequest -Uri $url -OutFile $dest -UseBasicParsing
      if ((Test-Path $dest) -and (Get-Item $dest).Length -gt 0) { return }
      throw "empty file"
    } catch {
      if (Test-Path $dest) { Remove-Item $dest -Force -ErrorAction SilentlyContinue }
      Write-Warning "$what download attempt $try failed: $($_.Exception.Message)"
      if ($try -lt 3) { Start-Sleep -Seconds 5 }
    }
  }
  throw "Could not download $what from $url"
}

# Authenticode check: warn (not fail) if the signature is not valid or not from the expected signer.
function Test-Signed([string]$what, [string]$file, [string]$signer) {
  $sig = Get-AuthenticodeSignature -FilePath $file
  $subj = if ($sig.SignerCertificate) { $sig.SignerCertificate.Subject } else { "(none)" }
  if ($sig.Status -eq "Valid" -and $subj -like "*$signer*") { Write-Host "  $what signature OK ($signer)" }
  else { Write-Warning "$what signature is $($sig.Status), signer $subj (expected $signer). Check the file before taking it inside." }
}

# Version and bitness of a python.exe, e.g. "3.12 64"; $null if it does not run.
function Get-PyInfo([string]$exe) {
  if (-not $exe -or -not (Test-Path $exe)) { return $null }
  $eap = $ErrorActionPreference; $ErrorActionPreference = "Continue"
  try { $out = & $exe -c "import sys,struct; print('%d.%d %d' % (sys.version_info[0], sys.version_info[1], struct.calcsize('P')*8))" 2>$null }
  catch { $out = $null }
  finally { $ErrorActionPreference = $eap }
  if ($LASTEXITCODE -ne 0 -or -not $out) { return $null }
  return "$out".Trim()
}

# Find a 64-bit Python $PythonVersion: -Python, py launcher, then the usual folders.
function Find-Python {
  $want = "$PythonVersion 64"
  if ($Python) {
    $i = Get-PyInfo $Python
    if ($i -ne $want) { throw "-Python $Python is '$i', need 64-bit $PythonVersion." }
    return (Resolve-Path $Python).Path
  }
  if (Get-Command py -ErrorAction SilentlyContinue) {
    $eap = $ErrorActionPreference; $ErrorActionPreference = "Continue"
    $p = & py "-$PythonVersion-64" -c "import sys; print(sys.executable)" 2>$null
    $ErrorActionPreference = $eap
    if ($LASTEXITCODE -eq 0 -and $p -and (Get-PyInfo "$p".Trim()) -eq $want) { return "$p".Trim() }
  }
  $nodot = $PythonVersion.Replace(".", "")
  foreach ($c in "$env:LOCALAPPDATA\Programs\Python\Python$nodot\python.exe", "$env:ProgramFiles\Python$nodot\python.exe") {
    if ((Get-PyInfo $c) -eq $want) { return $c }
  }
  foreach ($c in @(Get-Command python.exe -All -ErrorAction SilentlyContinue)) {
    if ($c.Source -notlike "*WindowsApps*" -and (Get-PyInfo $c.Source) -eq $want) { return $c.Source }
  }
  return $null
}

Step 1 "Python installer (bundled for KB PCs without 64-bit Python $PythonVersion)" "Check the internet connection or pass -Python C:\path\to\python.exe (64-bit 3.12)."
$pyInst = Join-Path $off "python-installer.exe"
if (-not (Test-Path $pyInst)) { Get-File "Python installer" $PythonInstallerUrl $pyInst } else { Write-Host "  already downloaded" }
Test-Signed "Python installer" $pyInst "Python Software Foundation"
$pyFull = ([regex]::Match($PythonInstallerUrl, "python-([\d.]+)-amd64")).Groups[1].Value

$pyExe = Find-Python
if (-not $pyExe) {
  $nodot = $PythonVersion.Replace(".", "")
  $target = "$env:LOCALAPPDATA\Programs\Python\Python$nodot"
  Write-Host "  No 64-bit Python $PythonVersion on this PC: installing the bundled one for this user into $target"
  Write-Host "  (PATH, file associations and the py launcher are not changed.)"
  $instArgs = "/quiet InstallAllUsers=0 PrependPath=0 AssociateFiles=0 Shortcuts=0 Include_launcher=0 " +
          "Include_test=0 Include_doc=0 Include_tcltk=0 `"TargetDir=$target`""
  $p = Start-Process -FilePath $pyInst -ArgumentList $instArgs -Wait -PassThru
  if ($p.ExitCode -ne 0) { throw "Python installer failed (exit code $($p.ExitCode))." }
  $pyExe = "$target\python.exe"
  if ((Get-PyInfo $pyExe) -ne "$PythonVersion 64") { throw "Python was installed but $pyExe does not run as 64-bit $PythonVersion." }
}
Write-Host "  Using $pyExe"

Step 2 "Build venv (used only on this PC, to build wheels and fetch models)" "Delete %TEMP%\intelkb-build-venv and run again."
$venv = Join-Path $env:TEMP "intelkb-build-venv"
if ((Get-PyInfo "$venv\Scripts\python.exe") -ne "$PythonVersion 64") {
  if (Test-Path $venv) { Remove-Item $venv -Recurse -Force }
  Invoke-Native "create build venv" { & $pyExe -m venv $venv }
}
$vpy = "$venv\Scripts\python.exe"
Invoke-Native "update pip in build venv" { & $vpy -m pip install --disable-pip-version-check -q --upgrade pip setuptools wheel }

if ($OnlyModels) {
  if (-not (Test-Path "$off\requirements.lock")) { throw "-OnlyModels needs an earlier full build (offline\requirements.lock is missing)." }
  Write-Host "`n[3/11] -OnlyModels: wheels and lock kept as they are"
} else {
Step 3 "Building wheels for Windows, Python $PythonVersion, and the hash lock (the longest step: torch and docling are large)" "A package without a Windows wheel needs a C compiler: pin an older version that has one in requirements.txt, or install the Microsoft C++ Build Tools on this build PC. A 'two versions' error: delete offline\wheels and run again."
# pip wheel on this Windows PC: binary wheels are downloaded as they are, and the few packages
# published only as source (pure Python) are built into wheels here, so the KB PC never builds.
# PyPI's torch wheels for Windows are CPU-only, so no extra index is needed.
if (-not $KeepWheels -and (Test-Path "$off\wheels")) { Get-ChildItem "$off\wheels" -Filter *.whl | Remove-Item -Force }
Invoke-Native "pip wheel (requirements)" {
  & $vpy -m pip wheel --disable-pip-version-check --prefer-binary -w "$off\wheels" -r "$root\requirements.txt" }
Invoke-Native "pip wheel (installer tools)" {
  & $vpy -m pip wheel --disable-pip-version-check --prefer-binary -w "$off\wheels" "pip" "setuptools>=68" "wheel" }
Invoke-Native "hash lock" {
  & $vpy "$root\scripts\make_lock.py" "$off\wheels" "$off\requirements.lock" "$off\requirements.pins.txt" }

}
Step 4 "Proving the lock: installing every package from offline\wheels with --require-hashes" "A hash mismatch means offline\wheels changed after the lock was written: run without -KeepWheels."
Invoke-Native "install from the lock (build venv)" {
  & $vpy -m pip install --disable-pip-version-check -q --no-index --find-links "$off\wheels" --require-hashes -r "$off\requirements.lock" }

Step 5 "Models (embeddings, PDF layout and tables, claim checker; about 1.5 GB)" "Check access to huggingface.co (proxy?). Re-running continues where it stopped."
if (-not $SkipModels) {
  $oldOffline = $env:HF_HUB_OFFLINE
  $env:HF_HUB_OFFLINE = $null
  $dl = @'
import sys
from fastembed import TextEmbedding
m = TextEmbedding(model_name=sys.argv[1], cache_dir=sys.argv[2])
print('fastembed model dim', len(list(m.embed(['test']))[0]))
'@
  $dlFile = Join-Path $env:TEMP "intelkb-model-dl.py"
  Set-Content -Path $dlFile -Value $dl -Encoding ascii
  $ok = $false
  foreach ($try in 1..3) {
    try { Invoke-Native "fastembed model download" { & $vpy $dlFile $Model "$off\models" }; $ok = $true; break } catch { }
    Write-Warning "Model download attempt $try failed; retrying in 10 s ..."
    Start-Sleep -Seconds 10
  }
  if (-not $ok) { throw "Could not download the embedding model $Model." }
  $fmArgs = @()
  if ($SkipReranker) { $fmArgs += @("--skip", "reranker") }
  Invoke-Native "BGE-M3, HHEM and re-ranker download" { & $vpy "$root\scripts\fetch_models.py" "$off\models" @fmArgs }
  $doclingTools = Join-Path $venv "Scripts\docling-tools.exe"
  if (-not (Test-Path $doclingTools)) { throw "docling-tools.exe is missing from the build venv (is docling in requirements.txt?)." }
  $dm = @($DoclingModels -split "\s+" | Where-Object { $_ })
  $okDocling = Invoke-Native "Docling model download (docling-tools)" -NoThrow { & $doclingTools models download --output-dir "$off\models\docling" @dm }
  if (-not $okDocling) {
    # Fallback: the same download through docling's Python API (its keyword names differ between versions).
    $dd = @'
import inspect, sys
from pathlib import Path
from docling.utils.model_downloader import download_models
want = set(sys.argv[2:])
kw = {"output_dir": Path(sys.argv[1])}
params = inspect.signature(download_models).parameters
for name in params:
    if name.startswith("with_"):
        kw[name] = name[5:] in want
download_models(**{k: v for k, v in kw.items() if k in params})
print("docling models downloaded to", sys.argv[1])
'@
    $ddFile = Join-Path $env:TEMP "intelkb-docling-dl.py"
    Write-Utf8 $ddFile @($dd)
    Invoke-Native "Docling model download (Python API)" { & $vpy $ddFile "$off\models\docling" @dm }
  }
  $env:HF_HUB_OFFLINE = $oldOffline
} else { Write-Host "  -SkipModels: keeping offline\models as it is" }
Invoke-Native "model manifest" {
  & $vpy "$root\scripts\model_manifest.py" "$off\models" "bge-m3=bge-m3@Xenova/bge-m3" "docling=docling@docling-project/docling-models" `
     "hhem=hhem@vectara/hallucination_evaluation_model" "reranker=reranker@onnx-community/bge-reranker-v2-m3-ONNX" `
     "fastembed=.@$Model" }

Write-Host "  Checking the models load OFFLINE from offline\models (embeddings, claim checker files, Docling files) ..."
$chk = @'
import sys, os
os.environ['HF_HUB_OFFLINE'] = '1'
from fastembed import TextEmbedding
try:
    m = TextEmbedding(model_name=sys.argv[1], cache_dir=sys.argv[2], local_files_only=True)
except TypeError:
    m = TextEmbedding(model_name=sys.argv[1], cache_dir=sys.argv[2])
print('fastembed offline load OK, dim', len(list(m.embed(['offline check']))[0]))
import onnxruntime as ort
sess = ort.InferenceSession(os.path.join(sys.argv[2], 'bge-m3', 'onnx', 'model_int8.onnx'), providers=['CPUExecutionProvider'])
print('bge-m3 ONNX loads OK, inputs', [i.name for i in sess.get_inputs()])
from tokenizers import Tokenizer
t = Tokenizer.from_file(os.path.join(sys.argv[2], 'bge-m3', 'tokenizer.json'))
print('bge-m3 tokenizer OK,', len(t.encode('\u05e9\u05dc\u05d5\u05dd world').ids), 'tokens')
for sub, must in (('hhem/model', 'model.safetensors'), ('hhem/flan-t5-base', 'tokenizer.json')):
    f = os.path.join(sys.argv[2], *sub.split('/'), must)
    if not os.path.isfile(f):
        raise SystemExit('missing ' + f)
    print(sub, 'OK')
dd = os.path.join(sys.argv[2], 'docling')
n = sum(len(fs) for _, _, fs in os.walk(dd))
if n == 0:
    raise SystemExit('docling models missing in ' + dd)
print('docling models OK,', n, 'files')
'@
$chkFile = Join-Path $env:TEMP "intelkb-model-check.py"
Set-Content -Path $chkFile -Value $chk -Encoding ascii
Invoke-Native "offline model check" { & $vpy $chkFile $Model "$off\models" }
Write-Host "  Loading the claim checker (HHEM, transformers 5) and Docling OFFLINE (warnings only) ..."
[void](Invoke-Native "claim checker and Docling load test" -NoThrow { & $vpy "$root\scripts\check_models.py" "$off\models" --out "$off\model-check.json" })

$mingit = Join-Path $off "mingit.zip"
$stamp = Join-Path $off "mingit.version"
$mingitName = if (Test-Path $stamp) { (Get-Content $stamp -Raw).Trim() } else { "" }
$vc = Join-Path $off "vc_redist.x64.exe"
if (-not $OnlyModels) {
Step 6 "Git for Windows (MinGit, portable; used only if the KB PC has no Git)" "Optional: a failure here only warns. To force a version pass -MinGitUrl <url of MinGit-x.y.z-64-bit.zip>."
# Never fatal: the bundle needs MinGit only for a KB PC without Git (install.ps1 says so if both are missing).
# Order: -MinGitUrl; GitHub API (with GITHUB_TOKEN if set); the releases/latest web page redirect
# (works when the API is rate-limited or blocked, e.g. 403 behind a company proxy); an already downloaded zip.
$mgNote = ""
if (-not $MinGitUrl) {
  $rel = $null
  $hdr = @{ "User-Agent" = "intelkb-build" }
  if ($env:GITHUB_TOKEN) { $hdr["Authorization"] = "Bearer $($env:GITHUB_TOKEN)" }
  foreach ($try in 1..2) {
    try { $rel = Invoke-RestMethod -Uri "https://api.github.com/repos/git-for-windows/git/releases/latest" -Headers $hdr -UseBasicParsing; break }
    catch { Write-Warning "GitHub API attempt $try failed: $($_.Exception.Message)"; Start-Sleep -Seconds 3 }
  }
  if ($rel) {
    $asset = @($rel.assets | Where-Object { $_.name -match '^MinGit-[\d.]+-64-bit\.zip$' }) | Select-Object -First 1
    if ($asset) { $MinGitUrl = $asset.browser_download_url; $mingitName = $asset.name }
  }
  if (-not $MinGitUrl) {
    try {
      $resp = Invoke-WebRequest -Uri "https://github.com/git-for-windows/git/releases/latest" -UseBasicParsing -Headers @{ "User-Agent" = "intelkb-build" }
      $final = ""
      if ($resp.BaseResponse.ResponseUri) { $final = $resp.BaseResponse.ResponseUri.AbsoluteUri }
      elseif ($resp.BaseResponse.RequestMessage) { $final = $resp.BaseResponse.RequestMessage.RequestUri.AbsoluteUri }
      if ($final -match '/tag/(v(\d+\.\d+\.\d+)\.windows\.(\d+))$') {
        $tag = $Matches[1]; $ver = $Matches[2]; $n = [int]$Matches[3]
        $file = if ($n -le 1) { "MinGit-$ver-64-bit.zip" } else { "MinGit-$ver.$n-64-bit.zip" }
        $MinGitUrl = "https://github.com/git-for-windows/git/releases/download/$tag/$file"
        $mingitName = $file
        Write-Host "  GitHub API unavailable; latest release from the web page: $tag"
      } else { Write-Warning "Could not read the latest Git for Windows release from the web page ($final)." }
    } catch { Write-Warning "GitHub releases page failed: $($_.Exception.Message)" }
  }
} else {
  $mingitName = Split-Path $MinGitUrl -Leaf
}
if ($MinGitUrl -and (-not (Test-Path $mingit) -or -not (Test-Path $stamp) -or (Get-Content $stamp -Raw).Trim() -ne $mingitName)) {
  $tmpMg = "$mingit.download"
  try {
    if (Test-Path $tmpMg) { Remove-Item $tmpMg -Force }
    Get-File "MinGit" $MinGitUrl $tmpMg
    if (Test-Path $mingit) { Remove-Item $mingit -Force }
    Move-Item $tmpMg $mingit
    Set-Content -Path $stamp -Value $mingitName -Encoding ascii
  } catch { Write-Warning "MinGit download failed: $($_.Exception.Message)" }
}
if (Test-Path $mingit) {
  # Sanity check: the zip must contain cmd\git.exe
  Add-Type -AssemblyName System.IO.Compression.FileSystem
  $z = [IO.Compression.ZipFile]::OpenRead($mingit)
  try { $hasGit = @($z.Entries | Where-Object { $_.FullName -eq "cmd/git.exe" -or $_.FullName -eq "cmd\git.exe" }).Count -gt 0 }
  finally { $z.Dispose() }
  if (-not $hasGit) { Write-Warning "offline\mingit.zip has no cmd\git.exe; removed it. Pass -MinGitUrl."; Remove-Item $mingit -Force }
  else { Write-Host "  $((Get-Content $stamp -Raw -ErrorAction SilentlyContinue)) OK" }
}
if (-not (Test-Path $mingit)) {
  Write-Warning "No MinGit in the bundle. Install works only on a KB PC that already has Git; to add it later run this script again or pass -MinGitUrl."
}

Step 7 "Microsoft Visual C++ 2015-2022 runtime, x64 (installed only if missing)" "Check access to aka.ms / download.visualstudio.microsoft.com."
if (-not (Test-Path $vc)) { Get-File "VC++ runtime" $VcRedistUrl $vc } else { Write-Host "  already downloaded" }
Test-Signed "VC++ runtime" $vc "Microsoft Corporation"
# WinSW for the optional Windows service (scripts\service.ps1); pinned by SHA-256, a mismatch stops the build.
New-Item -ItemType Directory -Force -Path "$off\tools" | Out-Null
$winsw = "$off\tools\WinSW-x64.exe"
if (-not (Test-Path $winsw) -or (Get-FileHash $winsw -Algorithm SHA256).Hash.ToLower() -ne $WinSWSha256.ToLower()) {
  if (Test-Path $winsw) { Remove-Item $winsw -Force }
  Get-File "WinSW" $WinSWUrl $winsw
}
$wsHash = (Get-FileHash $winsw -Algorithm SHA256).Hash.ToLower()
if ($wsHash -ne $WinSWSha256.ToLower()) { Remove-Item $winsw -Force; throw "WinSW SHA-256 $wsHash does not match the pinned $WinSWSha256." }
Write-Host "  WinSW OK (SHA-256 pinned)"

Step "7b" "Standard name lists for alias tables (Wikidata, GeoNames, ISO/CLDR; all off until you name one)" "Wikidata or GeoNames may be slow or down: run again later, or pass -SkipAliasLists."
if (-not $SkipAliasLists) {
  New-Item -ItemType Directory -Force -Path "$off\alias_lists" | Out-Null
  $alArgs = @($AliasListArgs -split "\s+" | Where-Object { $_ })
  # Warnings only: a list that fails keeps its last copy; manifest.json records the error.
  [void](Invoke-Native "fetch_alias_lists.py" -NoThrow { & $vpy "$root\scripts\fetch_alias_lists.py" "$off\alias_lists" @alArgs })
  if (Test-Path "$off\alias_lists\manifest.json") {
    $alMan = Get-Content "$off\alias_lists\manifest.json" -Raw | ConvertFrom-Json
    foreach ($p in $alMan.lists.PSObject.Properties) { Write-Host ("  {0}: {1} names, {2}" -f $p.Name, $p.Value.rows, $p.Value.licence) }
  }
} else { Write-Host "  -SkipAliasLists: skipped (offline\alias_lists kept as it is)" }

Step "7c" "Developer docs for coding agents inside (library API reference, upstream docs, Python docs; warnings only)" "Optional: pass -SkipDevDocs. PyPI, GitHub or docs.python.org may be blocked by a proxy: what fails is listed in offline\devdocs\README.md."
if (-not $SkipDevDocs) {
  # Uses the build venv: the same package versions as the lock. Never fatal; parts that fail are listed
  # under "What is missing" in offline\devdocs\README.md and in manifest.json.
  $ddArgs = @($DevDocsArgs -split "\s+" | Where-Object { $_ })
  $okDd = Invoke-Native "build_devdocs.py" -NoThrow { & $vpy "$root\scripts\build_devdocs.py" "$off\devdocs" @ddArgs }
  if (-not $okDd) { Write-Warning "Developer docs incomplete or missing; the bundle works without them (see docs\DEVDOCS.md)." }
  if (Test-Path "$off\devdocs") {
    $ddMB = [math]::Round(((Get-ChildItem -Recurse -File "$off\devdocs" | Measure-Object Length -Sum).Sum / 1MB), 1)
    Write-Host "  offline\devdocs: $ddMB MB"
  }
} else { Write-Host "  -SkipDevDocs: skipped (offline\devdocs kept as it is)" }

Step 8 "Security: SBOM, vulnerability audit, offline scanner (warnings only)" "These steps only warn; pass -SkipSecurity to leave them out."
if (-not $SkipSecurity) {
  # Build-time tools live in their own venv; they are not part of the bundle.
  $tv = Join-Path $env:TEMP "intelkb-tools-venv"
  if ((Get-PyInfo "$tv\Scripts\python.exe") -ne "$PythonVersion 64") {
    if (Test-Path $tv) { Remove-Item $tv -Recurse -Force }
    Invoke-Native "create tools venv" { & $pyExe -m venv $tv }
  }
  $tpy = "$tv\Scripts\python.exe"
  $okTools = Invoke-Native "install cyclonedx-bom and pip-audit (build-time only)" -NoThrow {
    & $tpy -m pip install --disable-pip-version-check -q --upgrade cyclonedx-bom pip-audit }
  if ($okTools) {
    [void](Invoke-Native "SBOM (CycloneDX)" -NoThrow {
      & "$tv\Scripts\cyclonedx-py.exe" requirements "$off\requirements.pins.txt" --output-format JSON --output-file "$off\security\sbom.cdx.json" })
    [void](Invoke-Native "pip-audit" -NoThrow {
      & "$tv\Scripts\pip-audit.exe" -r "$off\requirements.lock" --require-hashes --disable-pip --format json --output "$off\security\pip-audit.json" })
    # Readable table: package, version, advisory, fixed version, accepted or open (config\security_exceptions.toml).
    [void](Invoke-Native "pip-audit table" -NoThrow {
      & $tpy "$root\scripts\security_scan.py" audit-table "$off\security\pip-audit.json" --exceptions "$root\config\security_exceptions.toml" --out "$off\security\pip-audit.txt" })
  }
  # osv-scanner + its offline PyPI database, so the same scan can run inside the closed network.
  # The scanner lays out its own cache (--download-offline-databases); the manual all.zip is a fallback.
  # The scan reads the pinned packages without re-resolving them, has a timeout, and only warns.
  $osv = Join-Path $off "security\osv"
  New-Item -ItemType Directory -Force -Path "$osv\osv-scanner\PyPI" | Out-Null
  $haveOsv = $false
  # Pin with -OsvScannerVersion vX.Y.Z (else the latest release) and -OsvScannerSha256 (checked when given).
  $osvUrl = $OsvScannerUrl
  if (-not $osvUrl) {
    if ($OsvScannerVersion) { $osvUrl = "https://github.com/google/osv-scanner/releases/download/$OsvScannerVersion/osv-scanner_windows_amd64.exe" }
    else { $osvUrl = "https://github.com/google/osv-scanner/releases/latest/download/osv-scanner_windows_amd64.exe" }
  }
  try { Get-File "osv-scanner" $osvUrl "$osv\osv-scanner.exe"; $haveOsv = $true }
  catch { Write-Warning "osv-scanner could not be downloaded; the offline scan is skipped ($($_.Exception.Message))." }
  if ($haveOsv) {
    $osvHash = (Get-FileHash "$osv\osv-scanner.exe" -Algorithm SHA256).Hash.ToLower()
    if ($OsvScannerSha256) {
      if ($osvHash -ne $OsvScannerSha256.ToLower()) {
        Write-Warning "osv-scanner SHA-256 $osvHash does not match the pinned ${OsvScannerSha256}: not bundled, the offline scan is skipped."
        Remove-Item "$osv\osv-scanner.exe" -Force -ErrorAction SilentlyContinue; $haveOsv = $false
      } else { Write-Host "  osv-scanner SHA-256 matches the pinned value" }
    } else {
      Write-Warning "osv-scanner is not pinned (no -OsvScannerSha256). Downloaded SHA-256: $osvHash. Pin it with -OsvScannerVersion and -OsvScannerSha256 for reproducible bundles."
    }
    if ($haveOsv) { Set-Content -Path "$osv\osv-scanner.sha256" -Value "$osvHash  osv-scanner.exe ($osvUrl)" -Encoding ascii }
  }
  if ($haveOsv) {
    try { Get-File "OSV PyPI database (fallback copy)" $OsvPypiDbUrl "$osv\osv-scanner\PyPI\all.zip" }
    catch { Write-Warning "OSV PyPI database could not be downloaded directly ($($_.Exception.Message)); trying through osv-scanner." }
    $sbomArg = @(); if (Test-Path "$off\security\sbom.cdx.json") { $sbomArg = @("--sbom", "$off\security\sbom.cdx.json") }
    [void](Invoke-Native "osv-scanner (offline database)" -NoThrow {
      & $pyExe "$root\scripts\security_scan.py" osv --exe "$osv\osv-scanner.exe" --cache $osv --lock "$off\requirements.pins.txt" @sbomArg --download --report "$off\security\osv-report.txt" --timeout 600 })
  } elseif (Test-Path $osv) { Remove-Item $osv -Recurse -Force -ErrorAction SilentlyContinue }
} else { Write-Host "  -SkipSecurity: skipped" }
}  # end of: not -OnlyModels

Step 9 "Writing manifest.json, versions.txt and bundle-pins\ (for installs from inside mirrors)"
# Record the MinGit that is really in the bundle: the name in the mingit.version stamp written next to the
# downloaded zip, not the release that was looked up (a failed download keeps the older zip, or none).
$mingitName = "none"
if (Test-Path $mingit) {
  $mingitName = "unknown"
  if (Test-Path $stamp) {
    $stampText = (Get-Content $stamp -Raw -ErrorAction SilentlyContinue)
    if ($stampText -and $stampText.Trim()) { $mingitName = $stampText.Trim() }
  }
}
$mingitVer = ([regex]::Match($mingitName, 'MinGit-([\d.]+)-')).Groups[1].Value
$vcVer = if (Test-Path $vc) { (Get-Item $vc).VersionInfo.FileVersion } else { "" }
$wheels = @(Get-ChildItem "$off\wheels" -Filter *.whl).Count
$commit = ""
try { $commit = (& git -C $root describe --always --dirty 2>$null) } catch { }
# The repo may have been updated by copying files, so the commit alone may not name the code: hash intelkb\ too.
$codeHash = ""
try { $codeHash = (& $pyExe -c "import hashlib,pathlib,sys; r=pathlib.Path(sys.argv[1]); h=hashlib.sha256(); [h.update(p.relative_to(r).as_posix().encode()+b'\0'+p.read_bytes()) for p in sorted(r.rglob('*.py'))]; print(h.hexdigest()[:16])" "$root\intelkb" 2>$null) } catch { }
$modelsMan = Get-Content "$off\models\manifest.json" -Raw | ConvertFrom-Json
$modelNames = @($modelsMan.models.PSObject.Properties | ForEach-Object { "$($_.Name) ($($_.Value.repo))" })
# Developer docs are expected but not required: record what is there, never fail.
$devdocs = "none"
if (Test-Path "$off\devdocs\manifest.json") {
  try {
    $ddMan = Get-Content "$off\devdocs\manifest.json" -Raw | ConvertFrom-Json
    $ddPk = @($ddMan.packages.PSObject.Properties)
    $ddUp = @($ddPk | Where-Object { $_.Value.upstream -and $_.Value.upstream.status -eq "ok" }).Count
    $ddPy = if ($ddMan.python_docs -and $ddMan.python_docs.status -eq "ok") { "python $($ddMan.python_docs.version) docs" } else { "no python docs" }
    $ddMB = [math]::Round(((Get-ChildItem -Recurse -File "$off\devdocs" | Measure-Object Length -Sum).Sum / 1MB), 0)
    $devdocs = "$($ddPk.Count) packages, upstream docs for $ddUp, $ddPy, $ddMB MB"
  } catch { $devdocs = "present (manifest unreadable)" }
} else { Write-Warning "offline\devdocs is missing (optional): coding agents inside will have no library docs. Run without -SkipDevDocs." }
$bundle = [ordered]@{
  build_date = (Get-Date -Format s); built_on = [Environment]::OSVersion.VersionString; git_commit = "$commit".Trim(); code_sha256 = "$codeHash".Trim()
  python = $pyFull; wheel_tag = "cp$($PythonVersion.Replace('.', '')) win_amd64"; wheels = $wheels
  mingit = $mingitName; vc_redist = $vcVer; models = $modelNames; devdocs = $devdocs
  lock = "requirements.lock"; sbom = $(if (Test-Path "$off\security\sbom.cdx.json") { "security/sbom.cdx.json" } else { "" })
}
Write-Utf8 "$off\manifest.json" @($bundle | ConvertTo-Json -Depth 4)
@(
  "build_date   $(Get-Date -Format s)",
  "built_on     $([Environment]::OSVersion.VersionString)",
  "git_commit   $("$commit".Trim()) (git describe; -dirty = local changes)",
  "code_sha256  $("$codeHash".Trim()) (hash of intelkb\*.py)",
  "python       $pyFull (installer, 64-bit); wheels for cp$($PythonVersion.Replace('.', '')) win_amd64",
  "wheels       $wheels (hash-locked in requirements.lock)",
  "mingit       $mingitVer ($mingitName)",
  "vc_redist    $vcVer",
  "devdocs      $devdocs (optional)"
) + @($modelNames | ForEach-Object { "model        $_" }) | Set-Content -Encoding ascii "$off\versions.txt"

# bundle-pins\ (committed): lets the KB PC install from inside mirrors (route B). Warnings only.
$pinArgs = @("$root\scripts\bundle_pins.py", $off, "$root\bundle-pins",
             "--tool", "python-installer.exe=$PythonInstallerUrl", "--tool", "vc_redist.x64.exe=$VcRedistUrl",
             "--tool", "tools/WinSW-x64.exe=$WinSWUrl")
if ($MinGitUrl) { $pinArgs += @("--tool", "mingit.zip=$MinGitUrl") }
if (-not $OnlyModels) { $pinArgs += "--check-pypi" }
[void](Invoke-Native "bundle-pins (for installs from inside mirrors)" -NoThrow { & $vpy @pinArgs })
Write-Host "  Commit bundle-pins\ (git add bundle-pins; git commit) so the inside-mirror install (route B) can check its downloads."

Step 10 "Completeness: is everything in the bundle?" "A required item is missing: the line above names it. Run the same command again (finished downloads are reused); a part left out on purpose needs its -Skip switch."
$skipKeys = @()
if ($SkipReranker) { $skipKeys += "reranker" }
if ($SkipAliasLists) { $skipKeys += "alias_lists" }
if ($SkipSecurity) { $skipKeys += "security" }
$chkArgs = @("$root\scripts\bundle_check.py", $off, "--repo", $root)
if ($skipKeys.Count -gt 0) { $chkArgs += @("--skip", ($skipKeys -join ",")) }
Invoke-Native "completeness check" { & $vpy @chkArgs }

Step 11 "Checksums (and signature)"
$sums = @(Get-ChildItem -Recurse -File $off | Where-Object { $_.Name -ne "checksums.txt" -and $_.Name -ne "checksums.txt.minisig" -and $_.Name -ne ".verified.json" } |
  ForEach-Object { "{0}  {1}" -f (Get-FileHash $_.FullName -Algorithm SHA256).Hash.ToLower(), $_.FullName.Substring($root.Length + 1) })
Write-Utf8 "$off\checksums.txt" $sums
Write-Host "  $($sums.Count) files hashed"
if ($MinisignKey) {
  if (-not (Get-Command minisign.exe -ErrorAction SilentlyContinue)) { throw "-MinisignKey given but minisign.exe is not on PATH." }
  $tc = "intel-kb bundle $("$commit".Trim()) $(Get-Date -Format s)"
  Invoke-Native "minisign" { & minisign.exe -S -s $MinisignKey -m "$off\checksums.txt" -t $tc }
  Write-Host "  Signed: offline\checksums.txt.minisig (put the PUBLIC key in config\bundle-signing.pub inside)"
} else { Write-Host "  Not signed (no -MinisignKey). install.ps1 verifies a signature only when checksums.txt.minisig exists." }
$mb = [math]::Round(((Get-ChildItem -Recurse -File $off | Measure-Object Length -Sum).Sum / 1MB), 0)
Get-Content "$off\versions.txt" | ForEach-Object { Write-Host "  $_" }
$total = (Get-Date) - $script:t0
Write-Host ("Done ({0} MB, {1:hh\:mm\:ss}). Into the closed network: copy the whole folder (with offline\), or through Git: scripts\bundle_to_git.ps1 (route A). For route B commit bundle-pins\." -f $mb, $total) -ForegroundColor Green
