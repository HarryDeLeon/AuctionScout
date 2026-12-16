$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$timestamp = Get-Date -Format "yyyyMMdd-HHmmss"
$outDir = Join-Path $root "dist"
$staging = Join-Path $outDir ("AuctionScout-package-" + [guid]::NewGuid().ToString("N"))
$zipPath = Join-Path $outDir ("AuctionScout-{0}.zip" -f $timestamp)

$packageFiles = @(
    "README.md",
    "LICENSE.md",
    "docker-compose.yml",
    "run-auctionscout.bat",
    "package-auctionscout.bat",
    "package-auctionscout.ps1",
    "backend\Dockerfile",
    "backend\.dockerignore",
    "backend\pyproject.toml",
    "frontend\Dockerfile",
    "frontend\.dockerignore",
    "frontend\index.html",
    "frontend\package.json",
    "frontend\package-lock.json",
    "frontend\tsconfig.json",
    "frontend\vite.config.ts",
    "frontend\nginx\default.conf"
)

$excludedDirs = @("__pycache__", "node_modules", "dist", "build")
$frontendPatterns = @("*.ts", "*.tsx", "*.js", "*.jsx", "*.css", "*.svg", "*.png", "*.jpg", "*.jpeg", "*.webp", "*.ico", "*.woff", "*.woff2")

Write-Host "Preparing distribution package..."

if (-not (Test-Path $outDir)) {
    New-Item -ItemType Directory -Path $outDir | Out-Null
}

if (Test-Path $zipPath) {
    throw "Package already exists: $zipPath"
}

function Copy-PackageDirectory($source, $destination, $patterns) {
    New-Item -ItemType Directory -Path $destination -Force | Out-Null
    foreach ($item in Get-ChildItem -LiteralPath $source -Force) {
        if ($item.Name.StartsWith(".") -or ($item.Attributes -band [System.IO.FileAttributes]::ReparsePoint)) {
            continue
        }
        if ($item.PSIsContainer) {
            if ($excludedDirs -contains $item.Name) {
                continue
            }
            Copy-PackageDirectory $item.FullName (Join-Path $destination $item.Name) $patterns
            continue
        }
        foreach ($pattern in $patterns) {
            if ($item.Name -like $pattern) {
                Copy-Item -LiteralPath $item.FullName -Destination (Join-Path $destination $item.Name)
                break
            }
        }
    }
}

New-Item -ItemType Directory -Path $staging | Out-Null
try {
    foreach ($relative in $packageFiles) {
        $source = Join-Path $root $relative
        if (-not (Test-Path -LiteralPath $source -PathType Leaf)) {
            throw "Required package file not found: $relative"
        }
        if ((Get-Item -LiteralPath $source -Force).Attributes -band [System.IO.FileAttributes]::ReparsePoint) {
            throw "Package files cannot be links: $relative"
        }
        $target = Join-Path $staging $relative
        New-Item -ItemType Directory -Path (Split-Path -Parent $target) -Force | Out-Null
        Copy-Item -LiteralPath $source -Destination $target
    }

    foreach ($relative in @("backend\app", "frontend\src")) {
        $source = Join-Path $root $relative
        if (-not (Test-Path -LiteralPath $source -PathType Container)) {
            throw "Required package directory not found: $relative"
        }
        if ((Get-Item -LiteralPath $source -Force).Attributes -band [System.IO.FileAttributes]::ReparsePoint) {
            throw "Package directories cannot be links: $relative"
        }
        $patterns = if ($relative -eq "backend\app") { @("*.py") } else { $frontendPatterns }
        Copy-PackageDirectory $source (Join-Path $staging $relative) $patterns
    }

    Add-Type -AssemblyName System.IO.Compression
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    try {
        $archive = [System.IO.Compression.ZipFile]::Open($zipPath, [System.IO.Compression.ZipArchiveMode]::Create)
        try {
            foreach ($file in Get-ChildItem -LiteralPath $staging -File -Recurse -Force) {
                $entryName = $file.FullName.Substring($staging.Length + 1).Replace("\", "/")
                [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile(
                    $archive, $file.FullName, $entryName, [System.IO.Compression.CompressionLevel]::Optimal
                ) | Out-Null
            }
        } finally {
            $archive.Dispose()
        }
    } catch {
        if (Test-Path -LiteralPath $zipPath) {
            Remove-Item -LiteralPath $zipPath -Force
        }
        throw
    }
} finally {
    Remove-Item -LiteralPath $staging -Recurse -Force
}

Write-Host "Created package: $zipPath"
Write-Host "Share this zip file with users."
