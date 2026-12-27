$ErrorActionPreference = "Stop"
$compiler = Join-Path $env:WINDIR "Microsoft.NET\Framework64\v4.0.30319\csc.exe"
if (!(Test-Path -LiteralPath $compiler)) { throw "Install the .NET Framework 4.x x64 compiler." }
$out = Join-Path (Split-Path -Parent $PSScriptRoot) "build"
New-Item -ItemType Directory -Path $out -Force | Out-Null
$target = Join-Path $out "Sessao.exe"
& $compiler /nologo /target:exe /platform:x64 /optimize+ "/out:$target" (Join-Path $PSScriptRoot "Sessao.cs")
if ($LASTEXITCODE -ne 0) { throw "C# compilation failed" }
