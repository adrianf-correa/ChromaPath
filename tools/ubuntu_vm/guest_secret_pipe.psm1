Set-StrictMode -Version Latest

function Invoke-GuestSecretPipe {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory)][string]$Executable,
        [Parameter(Mandatory)][string[]]$Arguments,
        [Parameter(Mandatory)][Security.SecureString]$Secret,
        [int]$TimeoutMilliseconds = 45000,
        [scriptblock]$TaskProgressCallback,
        [switch]$PreserveProgramOutput
    )
    $taskInfo = [Diagnostics.ProcessStartInfo]::new()
    $taskInfo.FileName = $Executable
    $taskInfo.UseShellExecute = $false
    $taskInfo.CreateNoWindow = $true
    $taskInfo.RedirectStandardInput = $true
    $taskInfo.RedirectStandardOutput = $true
    $taskInfo.RedirectStandardError = $true
    $taskUtf8 = [Text.UTF8Encoding]::new($false)
    $taskInfo.StandardInputEncoding = $taskUtf8
    $taskInfo.StandardOutputEncoding = $taskUtf8
    $taskInfo.StandardErrorEncoding = $taskUtf8
    foreach ($taskArgument in $Arguments) { $taskInfo.ArgumentList.Add($taskArgument) }
    $taskProcess = [Diagnostics.Process]::new()
    $taskProcess.StartInfo = $taskInfo
    $taskStarted = $false
    $taskBstr = [IntPtr]::Zero
    $taskPlain = $null
    try {
        $taskBstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($Secret)
        $taskPlain = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($taskBstr)
        if ($taskPlain.Length -eq 0 -or $taskUtf8.GetByteCount($taskPlain) -gt 510 -or $taskPlain -match '[\r\n\x00]') {
            throw 'Invalid local input; no authentication attempted.'
        }
        $taskStarted = $taskProcess.Start()
        $taskOut = $taskProcess.StandardOutput.ReadToEndAsync()
        $taskErr = $taskProcess.StandardError.ReadToEndAsync()
        $taskProcess.StandardInput.WriteLine($taskPlain)
        $taskProcess.StandardInput.Close()
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($taskBstr)
        $taskBstr = [IntPtr]::Zero
        $taskPlain = $null
        $taskTimer = [Diagnostics.Stopwatch]::StartNew()
        $taskLastPulse = 0L
        while (-not $taskProcess.WaitForExit(1000)) {
            if ($taskTimer.ElapsedMilliseconds -ge $TimeoutMilliseconds) {
                $taskProcess.Kill() # Only the exact host CLI child owned by this call.
                $taskProcess.WaitForExit()
                throw 'Guest control timeout; VM was not shut down.'
            }
            if ($null -ne $TaskProgressCallback -and $taskTimer.ElapsedMilliseconds - $taskLastPulse -ge 30000) {
                $taskLastPulse = $taskTimer.ElapsedMilliseconds
                try { [void](& $TaskProgressCallback $taskTimer.ElapsedMilliseconds) }
                catch { Write-Host 'Monitoramento momentaneamente indisponível; compilação não será reiniciada.' -ForegroundColor Yellow }
            }
        }
        $taskOutputText = $taskOut.GetAwaiter().GetResult()
        $taskErrorText = $taskErr.GetAwaiter().GetResult()
        # Defensive exact-string redaction before returning any native diagnostics.
        $taskBstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($Secret)
        $taskPlain = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($taskBstr)
        # Guest commands never receive the authentication input: VBox consumes it.
        # Preserve their structured, non-secret stdout for parsing, otherwise a
        # password coinciding with a PUBLIC username/hash word would corrupt JSON.
        if (-not $PreserveProgramOutput) { $taskOutputText = $taskOutputText.Replace($taskPlain, '[REDACTED]') }
        $taskErrorText = $taskErrorText.Replace($taskPlain, '[REDACTED]')
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($taskBstr)
        $taskBstr = [IntPtr]::Zero
        $taskPlain = $null
        return [pscustomobject]@{
            ExitCode = $taskProcess.ExitCode
            Output = $taskOutputText
            Error = $taskErrorText
        }
    } finally {
        if ($taskBstr -ne [IntPtr]::Zero) { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($taskBstr) }
        $taskPlain = $null
        if ($taskStarted -and -not $taskProcess.HasExited) { $taskProcess.Kill(); $taskProcess.WaitForExit() }
        $taskProcess.Dispose()
    }
}

Export-ModuleMember -Function Invoke-GuestSecretPipe
