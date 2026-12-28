$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot
$target = Join-Path $repoRoot "integrations/xai-cookbook"
$commit = "251399fe661f59231f5044794c3b6cc4ecaffd89"

if (Test-Path $target) {
  throw "Target already exists: $target. Remove it or update it manually after reviewing local changes."
}

New-Item -ItemType Directory -Force -Path (Split-Path -Parent $target) | Out-Null
git clone https://github.com/xai-org/xai-cookbook.git $target
if ($LASTEXITCODE -ne 0) { throw "git clone failed" }
git -C $target checkout $commit
if ($LASTEXITCODE -ne 0) { throw "checkout of reviewed commit failed" }

Write-Host "xAI cookbook checked out at $commit"
