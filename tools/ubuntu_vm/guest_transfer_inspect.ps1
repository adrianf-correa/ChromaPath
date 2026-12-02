[CmdletBinding()]
param([switch]$CheckOnly)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
Import-Module (Join-Path $PSScriptRoot 'guest_secret_pipe.psm1') -Force
$taskVm = 'c12f6baf-5c17-4498-99eb-b48344edf250'
$taskVBox = 'C:\Program Files\Oracle\VirtualBox\VBoxManage.exe'
$taskProject = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$taskBundle = Join-Path $taskProject 'outputs\backend-investigation\ubuntu-vm\native-alignment-20261014'
$taskTransfer = '/home/adrian/chromapath-native-transfer-20261014-aa72e749c4fe4ab7a9a1244528e65e0a'
$taskPython = '/home/adrian/chromapath-vm/ChromaPath-validation/.venv-linux/bin/python'
$taskExpected = @{}
foreach ($taskLeaf in @('ChromaPath-native-inputs.zip', 'ChromaPath-native-inputs.zip.sha256')) {
    $taskSource = Join-Path $taskBundle $taskLeaf
    $taskExpected[$taskLeaf] = @{bytes=(Get-Item -LiteralPath $taskSource).Length; sha256=(Get-FileHash -LiteralPath $taskSource -Algorithm SHA256).Hash.ToLowerInvariant()}
}
if ($taskExpected['ChromaPath-native-inputs.zip'].sha256 -ne '0fe945985554cecee0ccf38efab9388f84133048d3dd5321e28abb04a3dd9564') { throw 'Local source kit changed.' }
$taskCode = @'
import hashlib, json, os, pwd, stat, sys
from pathlib import Path
root = Path(sys.argv[1])
assert str(root) == '/home/adrian/chromapath-native-transfer-20261014-aa72e749c4fe4ab7a9a1244528e65e0a'
assert os.getuid() == 1000 and pwd.getpwuid(os.getuid()).pw_name == 'adrian'
s = root.lstat()
assert stat.S_ISDIR(s.st_mode) and s.st_uid == os.getuid()
data = {'guest_transfer':str(root), 'uid':os.getuid(), 'guest_writes':False, 'files':{}}
for name in ('ChromaPath-native-inputs.zip', 'ChromaPath-native-inputs.zip.sha256'):
    p = root / name
    if not p.exists() and not p.is_symlink():
        data['files'][name] = {'exists':False}
        continue
    s = p.lstat()
    assert stat.S_ISREG(s.st_mode) and s.st_uid == os.getuid()
    h = hashlib.sha256()
    with p.open('rb') as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    item = {'exists':True, 'bytes':s.st_size, 'sha256':h.hexdigest()}
    if name.endswith('.sha256'):
        assert s.st_size <= 4096, 'Unexpected checksum file size'
        item['content_hex'] = p.read_bytes().hex()
    data['files'][name] = item
print('CHROMAPATH_TRANSFER_INSPECT_V1=' + json.dumps(data))
'@
if ($CheckOnly) {
    $taskExpected | ConvertTo-Json -Depth 5
    Write-Output 'Read-only diagnostic script checked; no authentication or guest execution.'
    exit
}
$taskOut = Join-Path $taskProject ('outputs\backend-investigation\ubuntu-vm\guest-transfer-inspect-20261014-' + [guid]::NewGuid().ToString('N'))
[void][IO.Directory]::CreateDirectory($taskOut)
$taskReceipt = [ordered]@{status='awaiting_local_password'; guest_writes=$false; guest_transfer=$taskTransfer; expected_host_files=$taskExpected; password_file_created=$false}
$taskSecure = $null
try {
    $Host.UI.RawUI.WindowTitle = 'ChromaPath - verificar transferencia (somente leitura)'
    Write-Host 'VERIFICAR TRANSFERÊNCIA - SOMENTE LEITURA' -ForegroundColor Cyan
    Write-Host 'Conferirá tamanho e SHA256 dos dois arquivos já copiados.'
    Write-Host 'Não copia, instala, extrai, prepara nem compila nada.'
    Write-Host 'Digite a senha localmente. Não será salva.'
    $taskSecure = Read-Host 'Senha do Ubuntu/adrian' -AsSecureString
    $taskResult = Invoke-GuestSecretPipe -Executable $taskVBox -Secret $taskSecure -TimeoutMilliseconds 60000 -PreserveProgramOutput -Arguments @(
        'guestcontrol', $taskVm, 'run', '--exe', $taskPython, '--username', 'adrian',
        '--passwordfile', 'stdin', '--cwd', '/home/adrian', '--timeout', '55000',
        '--wait-stdout', '--wait-stderr', '--', '-B', '-c', $taskCode, $taskTransfer
    )
    $taskReceipt['exit_code'] = $taskResult.ExitCode
    if ($taskResult.ExitCode -ne 0 -or $taskResult.Output -notmatch '(?m)^CHROMAPATH_TRANSFER_INSPECT_V1=(.+)$') {
        [IO.File]::WriteAllText((Join-Path $taskOut 'inspection-error.txt'), $taskResult.Error, [Text.UTF8Encoding]::new($false))
        throw 'Read-only inspection failed.'
    }
    $taskGuest = $Matches[1] | ConvertFrom-Json
    $taskReceipt['guest_inspection'] = $taskGuest
    $taskExact = $true
    foreach ($taskLeaf in @('ChromaPath-native-inputs.zip', 'ChromaPath-native-inputs.zip.sha256')) {
        $taskFile = $taskGuest.files.PSObject.Properties[$taskLeaf].Value
        if (-not $taskFile.exists) {
            Write-Host ($taskLeaf + ': não encontrado.') -ForegroundColor Yellow
            $taskExact = $false
            continue
        }
        $taskMatch = $taskFile.bytes -eq $taskExpected[$taskLeaf].bytes -and $taskFile.sha256 -eq $taskExpected[$taskLeaf].sha256
        $taskExact = $taskExact -and $taskMatch
        Write-Host ($taskLeaf + ': ' + $taskFile.bytes + ' bytes; idêntico ao Windows: ' + $taskMatch)
    }
    $taskReceipt['both_files_byte_exact'] = $taskExact
    $taskReceipt['status'] = 'read_only_transfer_inspection_completed'
    Write-Host 'VERIFICAÇÃO CONCLUÍDA. Nenhuma alteração na VM.' -ForegroundColor Green
} catch {
    $taskReceipt['status'] = 'read_only_inspection_stopped'
    Write-Host 'A verificação parou; não houve tentativa de corrigir ou copiar.' -ForegroundColor Yellow
} finally {
    if ($null -ne $taskSecure) { $taskSecure.Dispose(); $taskSecure = $null }
    [IO.File]::WriteAllText((Join-Path $taskOut 'inspection-report.json'), ($taskReceipt | ConvertTo-Json -Depth 10), [Text.UTF8Encoding]::new($false))
}
Write-Host ('Relatório sem senha: ' + $taskOut)
Write-Host 'Volte ao chat e avise quando concluir.'
[void](Read-Host 'Pressione Enter para fechar')
