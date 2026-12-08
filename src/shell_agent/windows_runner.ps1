$ErrorActionPreference = 'Stop'
$result = 'C:\ShellAgent\result'
$spec = Get-Content -LiteralPath 'C:\ShellAgent\input\command.json' -Raw -Encoding UTF8 | ConvertFrom-Json
$stdout = Join-Path $env:TEMP 'shell-agent.stdout'
$stderr = Join-Path $env:TEMP 'shell-agent.stderr'
$process = New-Object System.Diagnostics.Process
$process.StartInfo.FileName = $spec.executable
$process.StartInfo.Arguments = $spec.arguments
$process.StartInfo.WorkingDirectory = 'C:\ShellAgent\workspace'
$process.StartInfo.UseShellExecute = $false
$process.StartInfo.CreateNoWindow = $true
$process.StartInfo.RedirectStandardInput = $true
$process.StartInfo.RedirectStandardOutput = $true
$process.StartInfo.RedirectStandardError = $true

$outFile = [IO.File]::Create($stdout)
$errFile = [IO.File]::Create($stderr)
try {
    [void]$process.Start()
    $process.StandardInput.Close()
    $outCopy = $process.StandardOutput.BaseStream.CopyToAsync($outFile)
    $errCopy = $process.StandardError.BaseStream.CopyToAsync($errFile)
    $process.WaitForExit()
    $outCopy.GetAwaiter().GetResult()
    $errCopy.GetAwaiter().GetResult()
    $exitCode = $process.ExitCode
} finally {
    $outFile.Dispose()
    $errFile.Dispose()
    $process.Dispose()
}

$truncated = $false
foreach ($entry in @(@($stdout, 'stdout'), @($stderr, 'stderr'))) {
    $stream = [IO.File]::OpenRead($entry[0])
    $reader = New-Object IO.BinaryReader($stream)
    try {
        $truncated = $truncated -or ($stream.Length -gt $spec.outputLimit)
        [IO.File]::WriteAllBytes((Join-Path $result $entry[1]), $reader.ReadBytes($spec.outputLimit))
    } finally {
        $reader.Dispose()
    }
}
$metadata = @{ exitCode = $exitCode; truncated = $truncated } | ConvertTo-Json -Compress
[IO.File]::WriteAllText((Join-Path $result 'result.partial'), $metadata)
[IO.File]::Move((Join-Path $result 'result.partial'), (Join-Path $result 'result.json'))
