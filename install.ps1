# Installs the Almide UI CLI into ~\.almdui\bin (Windows) and puts it on the
# user's PATH.
#   irm https://raw.githubusercontent.com/almide/almide-ui/main/install.ps1 | iex
# $env:ALMIDE_UI_VERSION = "0.2.0" picks a release (default: the latest);
# $env:ALMIDE_UI_HOME moves the install (default ~\.almdui).
$ErrorActionPreference = "Stop"
$repo = "almide/almide-ui"
$home_ = if ($env:ALMIDE_UI_HOME) { $env:ALMIDE_UI_HOME } else { Join-Path $HOME ".almdui" }
$asset = "almdui-windows-x86_64.zip"
$url = if ($env:ALMIDE_UI_VERSION) { "https://github.com/$repo/releases/download/v$($env:ALMIDE_UI_VERSION.TrimStart('v'))/$asset" }
       else { "https://github.com/$repo/releases/latest/download/$asset" }

$tmp = Join-Path ([IO.Path]::GetTempPath()) ("almdui-" + [Guid]::NewGuid())
New-Item -ItemType Directory -Force $tmp | Out-Null
try {
  Write-Host "Downloading $url"
  Invoke-WebRequest -UseBasicParsing $url -OutFile (Join-Path $tmp $asset)
  # the release's SHA256SUMS: the download is the file that was built
  $sums = Join-Path $tmp "SHA256SUMS"
  $base = $url.Substring(0, $url.LastIndexOf('/'))
  $have = $true
  try { Invoke-WebRequest -UseBasicParsing "$base/SHA256SUMS" -OutFile $sums } catch { $have = $false }
  if ($have) {
    $want = ((Get-Content $sums | Where-Object { $_ -match " $([regex]::Escape($asset))$" }) -split ' ')[0]
    $got = (Get-FileHash -Algorithm SHA256 (Join-Path $tmp $asset)).Hash.ToLower()
    if (-not $want -or $want -ne $got) { throw "the download does not match the release's checksum ($asset)" }
    Write-Host "Checksum verified"
  } else { Write-Host "(this release has no SHA256SUMS: not verified)" }
  Expand-Archive -Force (Join-Path $tmp $asset) $tmp
  $bin = Join-Path $home_ "bin"
  New-Item -ItemType Directory -Force $bin | Out-Null
  Move-Item -Force (Join-Path $tmp "almdui.exe") (Join-Path $bin "almdui.exe")
} finally { Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue }

Write-Host "Installed $(& (Join-Path $bin 'almdui.exe') --version) in $bin"
$path = [Environment]::GetEnvironmentVariable("Path", "User")
if (-not (($path -split ";") -contains $bin)) {
  [Environment]::SetEnvironmentVariable("Path", (@($bin) + ($path -split ";" | Where-Object { $_ })) -join ";", "User")
  Write-Host "Added $bin to your PATH (new terminals see it)."
}
$env:Path = "$bin;$env:Path"
if (-not (Test-Path "$env:ProgramFiles\Git\bin\bash.exe")) {
  Write-Host "Almide UI runs its build scripts with Git Bash: install Git for Windows (https://git-scm.com/download/win)."
}
Write-Host ""
Write-Host "Then:  almdui new my-app; cd my-app; almdui dev"
Write-Host "       almdui doctor    # what each platform needs on this machine"
