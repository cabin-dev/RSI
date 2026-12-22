# Download public weights and a Windows CPU runtime to a local cache.
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
New-Item -ItemType Directory -Force -Path cache | Out-Null
function Get-VerifiedRelease([string]$url,[string]$dest,[string]$hash) {
    if (-not (Test-Path -LiteralPath $dest)) {
        curl.exe -fLsS --retry 2 -o $dest $url
        if ($LASTEXITCODE -ne 0) {throw "Download failed: $dest"}
    }
    if ((Get-FileHash -Algorithm SHA256 -LiteralPath $dest).Hash -ne $hash) {
        throw "SHA256 mismatch: $dest"
    }
}
Get-VerifiedRelease 'https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF/resolve/main/qwen2.5-coder-1.5b-instruct-q4_k_m.gguf' 'cache/coder.gguf' 'cc324af070c2ecbfd324a30884d2f951a7ff756aba85cb811a6ec436933bb046'
Get-VerifiedRelease 'https://github.com/ggml-org/llama.cpp/releases/download/b13494/llama-b13494-bin-win-cpu-x64.zip' 'cache/llama.zip' '60d3182c9ef369847771545e47a28904823e3309ca5c36044f1ab503c00acf9f'
if (-not (Test-Path 'cache/runtime/llama-completion.exe')) {
    Expand-Archive -LiteralPath 'cache/llama.zip' -DestinationPath 'cache/runtime'
}
Write-Output 'Ready. Use infer.py with cache/runtime/llama-completion.exe and cache/coder.gguf'
