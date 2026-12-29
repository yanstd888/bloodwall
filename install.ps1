# bloodwall installer (Windows, PowerShell).
#
# Downloads the windows-x86_64 release binary plus
# SHA256SUMS.txt from github.com/yanstd888/bloodwall, verifies
# the checksum, and installs it as bloodwall.exe in
# %LOCALAPPDATA%\Programs\bloodwall (override with
# $env:BLOODWALL_INSTALL_DIR). The checksum and the binary's
# own version report are checked before an existing install
# is replaced: on any mismatch nothing is installed and a
# previous bloodwall.exe is left untouched.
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
# Windows PowerShell 5.1 defaults can lack TLS 1.2.
try { [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12 } catch {}
$hostArch = $env:PROCESSOR_ARCHITEW6432
if (-not $hostArch) { $hostArch = $env:PROCESSOR_ARCHITECTURE }
if ($hostArch) { $hostArch = $hostArch.Trim() }
if (-not $hostArch) {
    throw "install.ps1: could not detect the Windows architecture; supported: x86_64 (AMD64) only"
}
if ($hostArch -ne "AMD64") {
    throw "install.ps1: no bloodwall binary for Windows architecture '$hostArch'; supported: x86_64 (AMD64) only"
}
function Invoke-NativeChecked {
    param([string]$Exe, [string[]]$NativeArgs)
    & $Exe @NativeArgs
    if ($LASTEXITCODE -ne 0) { throw "$Exe $($NativeArgs -join ' ') failed with exit code $LASTEXITCODE" }
}
$Repo = "yanstd888/bloodwall"
$InstallDir = if ($env:BLOODWALL_INSTALL_DIR) {
    [Environment]::ExpandEnvironmentVariables($env:BLOODWALL_INSTALL_DIR)
} elseif ($env:LOCALAPPDATA) {
    Join-Path $env:LOCALAPPDATA "Programs\bloodwall"
} else {
    throw "install.ps1: LOCALAPPDATA is not set; set BLOODWALL_INSTALL_DIR to choose an install directory"
}
# Resolve a relative override (or ~) against the current
# directory: the PATH advice below must name an absolute
# directory, never a cwd-relative one.
$InstallDir = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($InstallDir)

if (-not $Version) {
    # Resolve "latest" from the redirect, no API token needed.
    # The 302 shape differs by edition: Windows PowerShell 5.1
    # returns the response and records a redirection error,
    # while PowerShell 7 treats the 302 as an error and returns
    # nothing unless -SkipHttpErrorCheck is passed (a parameter
    # 5.1 does not have, hence the capability check). A network
    # failure is a terminating error on 7 despite
    # -ErrorAction SilentlyContinue, hence the try/catch; the
    # catch also reads the Location off the exception response
    # for editions that throw on the redirect itself.
    $latestParams = @{
        UseBasicParsing = $true
        MaximumRedirection = 0
        ErrorAction = "SilentlyContinue"
        ErrorVariable = "latestErrors"
    }
    if ((Get-Command Invoke-WebRequest).Parameters.ContainsKey("SkipHttpErrorCheck")) {
        $latestParams["SkipHttpErrorCheck"] = $true
    }
    $resp = $null
    $location = $null
    try {
        $resp = Invoke-WebRequest "https://github.com/$Repo/releases/latest" @latestParams
    } catch {
        $errResp = $_.Exception.Response
        if ($errResp) {
            try {
                if ($errResp.Headers.Location) { $location = [string]$errResp.Headers.Location }
            } catch { $location = $null }
            if (-not $location) {
                try { $location = $errResp.Headers["Location"] } catch { $location = $null }
            }
            if (-not $location -and $errResp.ResponseUri) {
                $location = $errResp.ResponseUri.AbsoluteUri
            }
        }
        if (-not $location) {
            throw "install.ps1: could not resolve the latest release version: $($_.Exception.Message); pass -Version vX.Y.Z to pin one"
        }
    }
    if (-not $location -and $resp -and $resp.Headers -and $resp.Headers.Location) {
        # Header values are a string array on PowerShell 7, a
        # plain string on 5.1.
        $location = @($resp.Headers.Location)[0]
    }
    if (-not $location -and $resp -and $resp.BaseResponse) {
        # The redirect was followed anyway; the effective URI
        # lives in ResponseUri (5.1) or
        # RequestMessage.RequestUri (7).
        if ($resp.BaseResponse.ResponseUri) {
            $location = $resp.BaseResponse.ResponseUri.AbsoluteUri
        } elseif ($resp.BaseResponse.RequestMessage -and $resp.BaseResponse.RequestMessage.RequestUri) {
            $location = $resp.BaseResponse.RequestMessage.RequestUri.AbsoluteUri
        }
    }
    if ($location) {
        $Version = (([string]$location).TrimEnd("/") -split "/")[-1]
    }
    if ($Version -notmatch '^v[0-9]+\.[0-9]+\.[0-9]+$') {
        $detail = ""
        if ($location) {
            $detail = " (redirected to $location)"
        } elseif ($latestErrors -and $latestErrors.Count -gt 0) {
            $detail = ": $($latestErrors[0].Exception.Message)"
        }
        throw "install.ps1: could not resolve the latest release version$detail; pass -Version vX.Y.Z to pin one"
    }
}
# Strict ASCII version shape, same as install.sh: the string
# goes into a URL and a filename. (\d would also match
# non-ASCII digits.)
if ($Version -notmatch '^v[0-9]+\.[0-9]+\.[0-9]+$') {
    throw "install.ps1: invalid version '$Version' (expected vX.Y.Z)"
}

$asset = "bloodwall-$Version-windows-x86_64.exe"
$base = "https://github.com/$Repo/releases/download/$Version"
$tmp = Join-Path ([System.IO.Path]::GetTempPath()) `
    ("bloodwall-install-" + [System.Guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $tmp | Out-Null
$stagingDir = $null

try {
    Write-Host "downloading $asset ($Version)"
    Invoke-WebRequest -UseBasicParsing "$base/$asset" -OutFile (Join-Path $tmp $asset)
    Invoke-WebRequest -UseBasicParsing "$base/SHA256SUMS.txt" `
        -OutFile (Join-Path $tmp "SHA256SUMS.txt")

    $expected = $null
    foreach ($line in Get-Content -LiteralPath (Join-Path $tmp "SHA256SUMS.txt")) {
        $parts = $line -split '\s+'
        # Accept the checksum filename bare, *-prefixed
        # (sha256sum binary mode), or single/double-quoted.
        $listed = if ($parts.Count -ge 2) { $parts[1].TrimStart('*').Trim("'").Trim('"') } else { "" }
        if ($parts.Count -ge 2 -and $listed -ceq $asset) {
            if ($parts[0] -notmatch '^[0-9a-fA-F]{64}$') {
                throw "install.ps1: malformed SHA-256 for $asset in SHA256SUMS.txt; refusing"
            }
            if ($expected) { throw "install.ps1: duplicate $asset entries in SHA256SUMS.txt; refusing" }
            $expected = $parts[0].ToLower()
        }
    }
    if (-not $expected) {
        throw "install.ps1: $asset not listed in SHA256SUMS.txt; refusing"
    }
    $actual = (Get-FileHash -LiteralPath (Join-Path $tmp $asset) `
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
    # Stage inside the install directory under the final name
    # and check the version report there, so a wrong or broken
    # download never replaces a working bloodwall.exe. The
    # final move is same-volume; if it fails (for example the
    # old binary is running and locked), the old install is
    # still intact.
    $stagingDir = Join-Path $InstallDir `
        (".bloodwall-staging-" + [System.Guid]::NewGuid().ToString("N"))
    New-Item -ItemType Directory -Path $stagingDir | Out-Null
    $staged = Join-Path $stagingDir "bloodwall.exe"
    Move-Item -LiteralPath (Join-Path $tmp $asset) -Destination $staged
    $reported = (& $staged version | Out-String).Trim()
    if ($LASTEXITCODE -ne 0) {
        throw "install.ps1: downloaded binary failed to report its version; nothing installed"
    }
    Write-Host $reported
    if ($reported -notlike "bloodwall $($Version.Substring(1)) (ruleset *") {
        throw "install.ps1: downloaded binary reports '$reported', expected $($Version.Substring(1)); nothing installed"
    }
    Move-Item -Force -LiteralPath $staged -Destination $dest
    Write-Host "installed $dest"

    $pathEntries = @($env:PATH -split ";" |
        ForEach-Object { $_.Trim() -replace '[\\/]+$', '' } |
        Where-Object { $_ })
    if ($pathEntries -notcontains ($InstallDir -replace '[\\/]+$', '')) {
        # Append to the User PATH only: copying $env:PATH (the
        # merged machine+user value) into the User variable
        # would duplicate every machine entry there.
        $escapedInstallDir = $InstallDir -replace "'", "''"
        Write-Host "note: $InstallDir is not on your PATH yet; add it with:"
        Write-Host "  `$userPath = [Environment]::GetEnvironmentVariable('PATH', 'User')"
        Write-Host "  [Environment]::SetEnvironmentVariable('PATH', ((`$userPath, '$escapedInstallDir') | Where-Object { `$_ }) -join ';', 'User')"
        Write-Host "  then open a new terminal"
    }

    if ($Init) {
        Invoke-NativeChecked $dest @("init")
        Invoke-NativeChecked $dest @("doctor")
    } else {
        Write-Host "next steps:"
        Write-Host "  bloodwall init    # merge hooks into Claude Code settings (backup made)"
        Write-Host "  bloodwall doctor  # read-only wiring check"
    }
} finally {
    if ($stagingDir) {
        Remove-Item -Recurse -Force -LiteralPath $stagingDir -ErrorAction SilentlyContinue
    }
    Remove-Item -Recurse -Force -LiteralPath $tmp -ErrorAction SilentlyContinue
}
