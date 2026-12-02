[CmdletBinding()]
param([switch]$SelfTest)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

# Local, interactive authentication. No credential files, arguments or env vars.
# The only guest command in this script is /usr/bin/id (read-only).
function Invoke-LocalSecretPipe {
    param(
        [string]$Executable,
        [string[]]$Arguments,
        [Security.SecureString]$Secret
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
    $taskBstr = [IntPtr]::Zero
    $taskPlain = $null
    try {
        $taskBstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($Secret)
        $taskPlain = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($taskBstr)
        if ($taskPlain.Length -eq 0 -or $taskUtf8.GetByteCount($taskPlain) -gt 510 -or $taskPlain -match '[\r\n\x00]') {
            throw 'Entrada vazia ou formato não suportado. Nenhuma tentativa de autenticação.'
        }
        [void]$taskProcess.Start()
        $taskOut = $taskProcess.StandardOutput.ReadToEndAsync()
        $taskErr = $taskProcess.StandardError.ReadToEndAsync()
        $taskProcess.StandardInput.WriteLine($taskPlain)
        $taskProcess.StandardInput.Close()
        # Clear this unmanaged buffer promptly; do not claim OS-wide memory erasure.
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($taskBstr)
        $taskBstr = [IntPtr]::Zero
        $taskPlain = $null
        if (-not $taskProcess.WaitForExit(45000)) {
            $taskProcess.Kill() # Exact helper subprocess created above, NOT the VM.
            $taskProcess.WaitForExit()
            throw 'Tempo de acesso esgotado. A VM não foi desligada.'
        }
        return [pscustomobject]@{
            ExitCode = $taskProcess.ExitCode
            Output = $taskOut.GetAwaiter().GetResult()
            Error = $taskErr.GetAwaiter().GetResult()
        }
    } finally {
        if ($taskBstr -ne [IntPtr]::Zero) { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($taskBstr) }
        $taskPlain = $null
        if ($taskProcess.Id -and -not $taskProcess.HasExited) { $taskProcess.Kill(); $taskProcess.WaitForExit() }
        $taskProcess.Dispose()
    }
}

if ($SelfTest) {
    # Public fixture ONLY. Never contacts the VM or asks for a real password.
    $taskFixture = ConvertTo-SecureString 'PUBLIC_PIPE_FIXTURE_20261014' -AsPlainText -Force
    try {
        $taskPython = 'C:\Users\drizi\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
        $taskTestCode = 'import sys; data=sys.stdin.buffer.read(); assert data==bytes.fromhex(''5055424c49435f504950455f464958545552455f32303236313031340d0a''); assert len(sys.argv)==1; print(''pipe_fixture_ok'')'
        $taskTest = Invoke-LocalSecretPipe -Executable $taskPython -Arguments @('-c', $taskTestCode) -Secret $taskFixture
        if ($taskTest.ExitCode -ne 0 -or $taskTest.Output.Trim() -ne 'pipe_fixture_ok') { throw 'Teste local do pipe falhou.' }
        Write-Output 'Teste de pipe local passou; nenhuma senha real ou execução Ubuntu.'
    } finally { $taskFixture.Dispose() }
    exit
}

$taskProject = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$taskReports = Join-Path $taskProject 'outputs\backend-investigation\ubuntu-vm\guest-access-20261014'
[void][IO.Directory]::CreateDirectory($taskReports)
$taskReportPath = Join-Path $taskReports ('access-' + [guid]::NewGuid().ToString('N') + '.json')
$taskReceipt = [ordered]@{
    status = 'awaiting_local_password'
    vm = 'Ubuntu Facul'
    vm_uuid = 'c12f6baf-5c17-4498-99eb-b48344edf250'
    username = 'adrian'
    guest_command = '/usr/bin/id'
    password_file_created = $false
    password_in_arguments_or_environment = $false
    preparation_executed = $false
    native_build_executed = $false
    runtime_changed = $false
}
$taskSecure = $null
try {
    [IO.File]::WriteAllText($taskReportPath, ($taskReceipt | ConvertTo-Json), [Text.UTF8Encoding]::new($false))
    $Host.UI.RawUI.WindowTitle = 'ChromaPath - senha Ubuntu - somente teste de acesso'
    Write-Host ''
    Write-Host 'CHROMAPATH - TESTE DE ACESSO AO UBUNTU' -ForegroundColor Cyan
    Write-Host 'VM: Ubuntu Facul | usuário: adrian'
    Write-Host 'Digite a senha do UBUNTU, não a do Windows.'
    Write-Host 'A senha será ocultada e não será salva em arquivo ou enviada ao chat.'
    Write-Host 'Só executaremos id: não copia, não instala e não compila.'
    Write-Host 'Para cancelar, use Ctrl+C ou feche esta janela.'
    Write-Host ''
    $taskSecure = Read-Host 'Senha do Ubuntu' -AsSecureString
    $taskArgs = @(
        'guestcontrol', $taskReceipt.vm_uuid, 'run',
        '--exe', '/usr/bin/id', '--username', 'adrian',
        '--passwordfile', 'stdin', '--timeout', '20000',
        '--wait-stdout', '--wait-stderr'
    )
    Write-Host 'Verificando acesso. Aguarde...' -ForegroundColor Yellow
    $taskResult = Invoke-LocalSecretPipe -Executable 'C:\Program Files\Oracle\VirtualBox\VBoxManage.exe' -Arguments $taskArgs -Secret $taskSecure
    $taskReceipt['vbox_exit_code'] = $taskResult.ExitCode
    if ($taskResult.ExitCode -eq 0 -and $taskResult.Output -match 'uid=(\d+)\(adrian\)' -and [int]$Matches[1] -ne 0) {
        $taskReceipt['guest_uid'] = [int]$Matches[1]
        $taskReceipt['status'] = 'authenticated_guest_id_verified'
        Write-Host 'ACESSO CONFIRMADO. Nenhuma preparação ou compilação foi iniciada.' -ForegroundColor Green
    } else {
        $taskReceipt['status'] = 'authentication_or_guest_control_failed'
        if ($taskResult.Error -match '(VERR_[A-Z0-9_]+|VBOX_E_[A-Z0-9_]+|E_ACCESSDENIED|E_FAIL|E_INVALIDARG)') {
            $taskReceipt['public_error_code'] = $Matches[1]
        }
        # Do not persist raw native output/error or any credential-related values.
        Write-Host 'ACESSO NÃO CONFIRMADO. Avise no chat; não tente reinstalar nada.' -ForegroundColor Yellow
    }
} catch {
    $taskReceipt['status'] = 'access_test_stopped'
    # No exception dump: conservative protection against accidental secret output.
    Write-Host 'Teste interrompido. Nenhuma alteração no Ubuntu foi solicitada.' -ForegroundColor Yellow
} finally {
    if ($null -ne $taskSecure) { $taskSecure.Dispose(); $taskSecure = $null }
    [IO.File]::WriteAllText($taskReportPath, ($taskReceipt | ConvertTo-Json), [Text.UTF8Encoding]::new($false))
}
Write-Host ''
Write-Host 'Volte ao chat e diga o resultado mostrado acima.'
Write-Host ('Relatório sem senha: ' + $taskReportPath)
[void](Read-Host 'Pressione Enter para fechar esta janela')
