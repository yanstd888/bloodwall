# bloodwall installer (Windows, PowerShell).
#
# Downloads the windows-x86_64 release binary plus
# SHA256SUMS.txt from github.com/yanstd888/bloodwall, verifies
# the checksum, and installs it as bloodwall.exe in
# %LOCALAPPDATA%\Programs\bloodwall (override with
# $env:BLOODWALL_INSTALL_DIR). A checksum mismatch is a hard
# failure: nothing is installed.
#
# Usage:
#   .\install.ps1 [-Init] [-Version v0.3.0]
#
# -Version defaults to the latest release. -Init also runs
# "bloodwall init" and "bloodwall doctor" after installing;
# without it the script only prints those next steps.
#
# Read this script before running it. That advice applies to
# every installer, including this one.
param(
    [switch]$Init,
    [string]$Version = $env:BLOODWALL_VERSION
)

$ErrorActionPreference = "Stop"
$Repo = "yanstd888/bloodwall"
$InstallDir = if ($env:BLOODWALL_INSTALL_DIR) {
    $env:BLOODWALL_INSTALL_DIR
} else {
    Join-Path $env:LOCALAPPDATA "Programs\bloodwall"
}

if (-not $Version) {
    $resp = Invoke-WebRequest "https://github.com/$Repo/releases/latest" `
        -MaximumRedirection 0 -ErrorAction SilentlyContinue
    $location = $resp.Headers.Location
    if (-not $location) {
        # PowerShell follows the redirect on some versions;
        # fall back to the effective URI.
        $location = $resp.BaseResponse.ResponseUri.AbsoluteUri
    }
    $Version = ($location -split "/")[-1]
}
if ($Version -notmatch '^v\d+\.\d+\.\d+$') {
    throw "install.ps1: could not resolve a release version ($Version)"
}

$asset = "bloodwall-$Version-windows-x86_64.exe"
$base = "https://github.com/$Repo/releases/download/$Version"
$tmp = Join-Path ([System.IO.Path]::GetTempPath()) `
    ("bloodwall-install-" + [System.Guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $tmp | Out-Null

try {
    Write-Host "downloading $asset ($Version)"
    Invoke-WebRequest "$base/$asset" -OutFile (Join-Path $tmp $asset)
    Invoke-WebRequest "$base/SHA256SUMS.txt" `
        -OutFile (Join-Path $tmp "SHA256SUMS.txt")

    $expected = $null
    foreach ($line in Get-Content (Join-Path $tmp "SHA256SUMS.txt")) {
        $parts = $line -split '\s+'
        if ($parts.Count -ge 2 -and $parts[1] -eq $asset) {
            $expected = $parts[0].ToLower()
        }
    }
    if (-not $expected) {
        throw "install.ps1: $asset not listed in SHA256SUMS.txt; refusing"
    }
    $actual = (Get-FileHash (Join-Path $tmp $asset) `
        -Algorithm SHA256).Hash.ToLower()
    if ($actual -ne $expected) {
        Write-Host "install.ps1: CHECKSUM MISMATCH for $asset"
        Write-Host "  expected $expected"
        Write-Host "  actual   $actual"
        throw "nothing installed"
    }
    Write-Host "checksum ok"

    New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
    $dest = Join-Path $InstallDir "bloodwall.exe"
    Move-Item -Force (Join-Path $tmp $asset) $dest
    Write-Host "installed $dest"
    & $dest version

    if (($env:PATH -split ";") -notcontains $InstallDir) {
        Write-Host "note: $InstallDir is not on your PATH yet; add it with:"
        Write-Host "  [Environment]::SetEnvironmentVariable('PATH', `"`$env:PATH;$InstallDir`", 'User')"
    }

    if ($Init) {
        & $dest init
        & $dest doctor
    } else {
        Write-Host "next steps:"
        Write-Host "  bloodwall init    # merge hooks into Claude Code settings (backup made)"
        Write-Host "  bloodwall doctor  # read-only wiring check"
    }
} finally {
    Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
}
