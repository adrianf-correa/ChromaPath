[CmdletBinding()]
param([switch]$CheckOnly)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
Import-Module (Join-Path $PSScriptRoot 'guest_secret_pipe.psm1') -Force

$taskVmUuid = 'c12f6baf-5c17-4498-99eb-b48344edf250'
$taskVBoxExe = 'C:\Program Files\Oracle\VirtualBox\VBoxManage.exe'
$taskProject = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$taskBundleDirectory = Join-Path $taskProject 'outputs\backend-investigation\ubuntu-vm\native-alignment-20261014'
$taskZip = Join-Path $taskBundleDirectory 'ChromaPath-native-inputs.zip'
$taskChecksum = $taskZip + '.sha256'
$taskExpectedSha = '0fe945985554cecee0ccf38efab9388f84133048d3dd5321e28abb04a3dd9564'
if ((Get-FileHash -LiteralPath $taskZip -Algorithm SHA256).Hash.ToLowerInvariant() -ne $taskExpectedSha) {
    throw 'Source kit differs; do not transfer or authenticate.'
}
if (([IO.File]::ReadAllText($taskChecksum)).Trim() -ne ($taskExpectedSha + '  ChromaPath-native-inputs.zip')) {
    throw 'Checksum file differs.'
}
if ($CheckOnly) {
    Write-Output 'Script and local kit checked. No authentication, transfer or Ubuntu preparation.'
    exit
}

$taskNonce = [guid]::NewGuid().ToString('N')
$taskHostOut = Join-Path $taskProject ('outputs\backend-investigation\ubuntu-vm\guest-preparation-20261014-' + $taskNonce)
[void][IO.Directory]::CreateDirectory($taskHostOut)
$taskReceiptPath = Join-Path $taskHostOut 'controller-report.json'
$taskGuestTransfer = '/home/adrian/chromapath-native-transfer-20261014-' + $taskNonce
$taskGuestKit = $taskGuestTransfer + '/native-kit'
$taskGuestWork = '/home/adrian/chromapath-native-alignment-20261014'
$taskGuestProject = '/home/adrian/chromapath-vm/ChromaPath-validation'
$taskGuestPython = $taskGuestProject + '/.venv-linux/bin/python'
$taskSecure = $null
$taskReceipt = [ordered]@{
    status = 'awaiting_local_password'
    vm_uuid = $taskVmUuid
    vm = 'Ubuntu Facul'
    username = 'adrian'
    host_output = $taskHostOut
    guest_transfer = $taskGuestTransfer
    guest_kit = $taskGuestKit
    guest_work = $taskGuestWork
    kit_sha256 = $taskExpectedSha
    password_file_created = $false
    native_build_executed = $false
    oracle_parity_executed = $false
    existing_runtime_changed = $false
    steps = @()
}

function Save-ControllerReceipt {
    [IO.File]::WriteAllText($taskReceiptPath, ($taskReceipt | ConvertTo-Json -Depth 14), [Text.UTF8Encoding]::new($false))
}

function Invoke-GuestStep {
    param([string]$Name, [string[]]$Arguments, [int]$Limit = 45000, [switch]$AllowFailure)
    $taskReceipt['status'] = $Name
    Save-ControllerReceipt
    Write-Host ('Etapa: ' + $Name) -ForegroundColor Cyan
    $taskCall = Invoke-GuestSecretPipe -Executable $taskVBoxExe -Arguments $Arguments -Secret $taskSecure -TimeoutMilliseconds $Limit -PreserveProgramOutput
    $taskStep = [ordered]@{name=$Name; exit_code=$taskCall.ExitCode}
    if ($taskCall.Error -match '(VERR_[A-Z0-9_]+|VBOX_E_[A-Z0-9_]+|E_ACCESSDENIED|E_FAIL|E_INVALIDARG)') {
        $taskStep['public_error_code'] = $Matches[1]
    }
    $taskReceipt['steps'] += @($taskStep)
    if ($taskCall.ExitCode -ne 0 -and -not $AllowFailure) {
        [IO.File]::WriteAllText((Join-Path $taskHostOut ($Name + '-error.txt')), $taskCall.Error, [Text.UTF8Encoding]::new($false))
    }
    Save-ControllerReceipt
    if (-not $AllowFailure -and $taskCall.ExitCode -ne 0) { throw ('Guest step stopped: ' + $Name) }
    return $taskCall
}

function Invoke-GuestProgram {
    param([string]$Name, [string]$Executable, [string[]]$GuestArguments = @(),
          [string]$Directory = '/home/adrian', [int]$Limit = 45000, [switch]$AllowFailure)
    $taskCommand = @('guestcontrol', $taskVmUuid, 'run', '--exe', $Executable,
                     '--username', 'adrian', '--passwordfile', 'stdin', '--cwd', $Directory,
                     '--timeout', [string]($Limit - 5000), '--wait-stdout', '--wait-stderr', '--') + $GuestArguments
    return Invoke-GuestStep -Name $Name -Arguments $taskCommand -Limit $Limit -AllowFailure:$AllowFailure
}

function Receive-PrivateFile {
    param([string]$GuestPath, [string]$HostName)
    $taskExists = Invoke-GuestProgram -Name ('check-result-' + $HostName) -Executable '/usr/bin/test' -GuestArguments @('-f', $GuestPath) -AllowFailure
    if ($taskExists.ExitCode -ne 0) { return $false }
    $taskTarget = Join-Path $taskHostOut $HostName
    if ([IO.Path]::GetDirectoryName($taskTarget) -ne $taskHostOut -or (Test-Path -LiteralPath $taskTarget)) {
        throw 'Report destination must be a new file in this controller output directory.'
    }
    $taskGuestDigest = Get-GuestFileDigest -GuestPath $GuestPath -Name ('digest-result-' + $HostName)
    [void](Invoke-GuestStep -Name ('receive-' + $HostName) -Arguments @(
        'guestcontrol', $taskVmUuid, 'copyfrom', '--username', 'adrian',
        '--passwordfile', 'stdin', $GuestPath, $taskTarget
    ))
    if ((Get-Item -LiteralPath $taskTarget).Length -ne $taskGuestDigest.bytes -or
        (Get-FileHash -LiteralPath $taskTarget -Algorithm SHA256).Hash.ToLowerInvariant() -ne $taskGuestDigest.sha256) {
        throw 'Received report differs from its guest source; preserve it and stop.'
    }
    $taskReceipt['steps'] += @([ordered]@{name=('verify-received-' + $HostName); bytes=$taskGuestDigest.bytes; sha256=$taskGuestDigest.sha256; byte_exact=$true})
    Save-ControllerReceipt
    return $true
}

function Get-GuestFileDigest {
    param([string]$GuestPath, [string]$Name)
    $taskDigestCode = @'
import hashlib, json, os, stat, sys
from pathlib import Path
p = Path(sys.argv[1])
s = p.lstat()
assert os.getuid() == 1000 and s.st_uid == os.getuid() and stat.S_ISREG(s.st_mode)
h = hashlib.sha256()
with p.open('rb') as f:
    while chunk := f.read(1024 * 1024):
        h.update(chunk)
assert p.stat().st_size == s.st_size
print('CHROMAPATH_FILE_DIGEST_V1=' + json.dumps({'bytes':s.st_size, 'sha256':h.hexdigest()}))
'@
    $taskDigestCall = Invoke-GuestProgram -Name $Name -Executable $taskGuestPython -GuestArguments @('-B', '-c', $taskDigestCode, $GuestPath)
    if ($taskDigestCall.Output -notmatch '(?m)^CHROMAPATH_FILE_DIGEST_V1=(.+)$') { throw 'File digest marker missing.' }
    return $Matches[1] | ConvertFrom-Json
}

try {
    Save-ControllerReceipt
    $Host.UI.RawUI.WindowTitle = 'ChromaPath - transferir e preparar no Ubuntu'
    Write-Host ''
    Write-Host 'CHROMAPATH - TRANSFERÊNCIA E PREPARAÇÃO' -ForegroundColor Cyan
    Write-Host 'Digite a senha do Ubuntu/adrian. Ficará oculta; não será salva.'
    Write-Host 'Esta etapa copia somente o kit para uma pasta NOVA e executa prepare.sh.'
    Write-Host 'Não instala ferramentas, não compila e não altera o runtime existente.'
    Write-Host 'Para cancelar antes de iniciar, use Ctrl+C ou feche esta janela.'
    $taskSecure = Read-Host 'Senha do Ubuntu' -AsSecureString

    # Read-only probe BEFORE ANY guest write. No scientific conversion/tests.
    $taskProbeCode = @'
import hashlib, json, os, pwd
from pathlib import Path
root = Path('/home/adrian/chromapath-vm/ChromaPath-validation')
manifest = json.loads((root / 'ubuntu-bundle-manifest.json').read_text())
for name, expected in manifest['files'].items():
    if hashlib.sha256((root / name).read_bytes()).hexdigest() != expected:
        raise RuntimeError('STOP: protected snapshot changed: ' + name)
work = Path('/home/adrian/chromapath-native-alignment-20261014')
data = dict(uid=os.getuid(), username=pwd.getpwuid(os.getuid()).pw_name, home=str(Path.home()),
            snapshot_files_verified=len(manifest['files']), scratch_exists=work.exists() or work.is_symlink())
print('CHROMAPATH_GUEST_PROBE_V1=' + json.dumps(data))
'@
    $taskProbeCall = Invoke-GuestProgram -Name 'verify-guest-and-protected-snapshot' -Executable $taskGuestPython -GuestArguments @('-B', '-c', $taskProbeCode)
    if ($taskProbeCall.Output -notmatch '(?m)^CHROMAPATH_GUEST_PROBE_V1=(.+)$') { throw 'Probe marker missing.' }
    $taskProbe = $Matches[1] | ConvertFrom-Json
    $taskReceipt['guest_probe'] = $taskProbe
    if ($taskProbe.uid -ne 1000 -or $taskProbe.username -ne 'adrian' -or $taskProbe.home -ne '/home/adrian' -or $taskProbe.snapshot_files_verified -ne 282) {
        throw 'Unexpected guest identity/home/snapshot. No guest writes allowed.'
    }
    if ($taskProbe.scratch_exists) {
        $taskReceipt['status'] = 'existing_scratch_preserved_preparation_not_repeated'
        [void](Receive-PrivateFile -GuestPath ($taskGuestWork + '/prepare-report.json') -HostName 'prepare-report.json')
        $taskReceipt['status'] = 'existing_scratch_preserved_preparation_not_repeated'
        Write-Host 'A pasta de preparo já existe. Preservei-a e parei sem repetir ou sobrescrever.' -ForegroundColor Yellow
    } else {
        $taskMkdirCode = 'import sys, stat; from pathlib import Path; p=Path(sys.argv[1]); assert p.parent==Path(''/home/adrian'') and p.name.startswith(''chromapath-native-transfer-20261014-''); p.mkdir(mode=0o700); assert stat.S_IMODE(p.stat().st_mode)==0o700; print(''PRIVATE_TRANSFER_DIR_OK'')'
        [void](Invoke-GuestProgram -Name 'create-new-private-transfer-directory' -Executable $taskGuestPython -GuestArguments @('-B', '-c', $taskMkdirCode, $taskGuestTransfer))
        # VBox NoReplace created empty files and reported success on the previous attempt.
        # Use only absent explicit filenames in our new private directory, then compare
        # exact size + SHA256. Preserve old directories. Test the tiny checksum first.
        $taskAbsentCode = @'
import os, stat, sys
from pathlib import Path
p = Path(sys.argv[1])
parent = p.parent
s = parent.lstat()
assert os.getuid() == 1000 and s.st_uid == os.getuid()
assert stat.S_ISDIR(s.st_mode) and stat.S_IMODE(s.st_mode) == 0o700
assert parent.parent == Path('/home/adrian') and parent.name.startswith('chromapath-native-transfer-20261014-')
assert p.name in ('ChromaPath-native-inputs.zip', 'ChromaPath-native-inputs.zip.sha256')
assert not p.exists() and not p.is_symlink(), 'STOP: preserve existing destination'
print('PRIVATE_DESTINATION_ABSENT')
'@
        foreach ($taskSource in @($taskChecksum, $taskZip)) {
            $taskLeaf = [IO.Path]::GetFileName($taskSource)
            $taskDestination = $taskGuestTransfer + '/' + $taskLeaf
            $taskAbsentCall = Invoke-GuestProgram -Name ('guard-new-destination-' + $taskLeaf) -Executable $taskGuestPython -GuestArguments @('-B', '-c', $taskAbsentCode, $taskDestination)
            if ($taskAbsentCall.Output -notmatch '(?m)^PRIVATE_DESTINATION_ABSENT\s*$') { throw 'Private absent destination not confirmed.' }
            $taskHostBytes = (Get-Item -LiteralPath $taskSource).Length
            $taskHostHash = (Get-FileHash -LiteralPath $taskSource -Algorithm SHA256).Hash.ToLowerInvariant()
            [void](Invoke-GuestStep -Name ('transfer-explicit-file-' + $taskLeaf) -Limit 180000 -Arguments @(
                'guestcontrol', $taskVmUuid, 'copyto', '--username', 'adrian', '--passwordfile', 'stdin',
                $taskSource, $taskDestination
            ))
            $taskGuestDigest = Get-GuestFileDigest -GuestPath $taskDestination -Name ('verify-file-bytes-' + $taskLeaf)
            if ($taskGuestDigest.bytes -ne $taskHostBytes -or $taskGuestDigest.sha256 -ne $taskHostHash) {
                $taskReceipt['file_mismatch'] = @{file=$taskLeaf; host_bytes=$taskHostBytes; host_sha256=$taskHostHash; guest_bytes=$taskGuestDigest.bytes; guest_sha256=$taskGuestDigest.sha256}
                throw 'Transferred file differs; no extraction or preparation allowed.'
            }
            $taskReceipt['steps'] += @([ordered]@{name=('verified-byte-exact-' + $taskLeaf); bytes=$taskHostBytes; sha256=$taskHostHash; byte_exact=$true})
            Save-ControllerReceipt
            Write-Host ($taskLeaf + ': tamanho e SHA256 idênticos ao Windows.') -ForegroundColor Green
        }
        $taskChecksumCall = Invoke-GuestProgram -Name 'verify-transferred-zip-sha256' -Executable '/usr/bin/sha256sum' -Directory $taskGuestTransfer -GuestArguments @('-c', 'ChromaPath-native-inputs.zip.sha256')
        if ($taskChecksumCall.Output -notmatch '(?m)^ChromaPath-native-inputs.zip: OK\s*$') { throw 'Transferred kit checksum not confirmed.' }
        [void](Invoke-GuestProgram -Name 'extract-only-into-new-kit-directory' -Executable '/usr/bin/unzip' -Directory $taskGuestTransfer -Limit 180000 -GuestArguments @('-n', 'ChromaPath-native-inputs.zip', '-d', $taskGuestKit))
        $taskPrepareCall = Invoke-GuestProgram -Name 'run-offline-preparation-only' -Executable '/bin/bash' -GuestArguments @($taskGuestKit + '/prepare.sh') -Limit 600000 -AllowFailure
        $taskReceipt['preparation_exit_code'] = $taskPrepareCall.ExitCode
        # Only program diagnostics, never VBox auth output or the local input.
        [IO.File]::WriteAllText((Join-Path $taskHostOut 'prepare-stdout.txt'), $taskPrepareCall.Output, [Text.UTF8Encoding]::new($false))
        [IO.File]::WriteAllText((Join-Path $taskHostOut 'prepare-stderr.txt'), $taskPrepareCall.Error, [Text.UTF8Encoding]::new($false))
        $taskReceived = Receive-PrivateFile -GuestPath ($taskGuestWork + '/prepare-report.json') -HostName 'prepare-report.json'
        if ($taskReceived) {
            [void](Receive-PrivateFile -GuestPath ($taskGuestWork + '/prepare-cargo.log') -HostName 'prepare-cargo.log')
            [void](Receive-PrivateFile -GuestPath ($taskGuestWork + '/packaging/Cargo.lock.aligned') -HostName 'Cargo.lock.aligned')
            [void](Receive-PrivateFile -GuestPath ($taskGuestWork + '/prepared-inputs-manifest.json') -HostName 'prepared-inputs-manifest.json')
            $taskPrepared = Get-Content -LiteralPath (Join-Path $taskHostOut 'prepare-report.json') -Raw | ConvertFrom-Json
            $taskReceipt['linux_preparation_status'] = $taskPrepared.status
            if ($taskPrepareCall.ExitCode -eq 0 -and $taskPrepared.status -eq 'inputs_prepared_build_not_started') {
                $taskReceipt['status'] = 'preparation_completed_reports_received_build_not_started'
                Write-Host 'PREPARAÇÃO CONCLUÍDA. Relatórios recebidos no Windows; build NÃO iniciada.' -ForegroundColor Green
            } else {
                $taskReceipt['status'] = 'preparation_stopped_reports_received_no_automatic_fix'
                Write-Host 'PREPARAÇÃO PAROU. Relatórios recebidos; não tente reinstalar ou apagar pastas.' -ForegroundColor Yellow
            }
        } else {
            $taskReceipt['status'] = 'preparation_stopped_without_report'
            Write-Host 'Preparação interrompida antes de gerar relatório; detalhes locais preservados.' -ForegroundColor Yellow
        }
    }
} catch {
    $taskReceipt['failed_at'] = $taskReceipt.status
    $taskReceipt['status'] = 'guest_workflow_stopped_no_automatic_retry'
    # Generic notice: never dump a credential-bearing exception or native auth text.
    Write-Host 'ETAPA INTERROMPIDA. Não houve tentativa automática de corrigir/instalar nada.' -ForegroundColor Yellow
} finally {
    if ($null -ne $taskSecure) { $taskSecure.Dispose(); $taskSecure = $null }
    Save-ControllerReceipt
}
Write-Host ('Relatórios sem senha: ' + $taskHostOut)
Write-Host 'Volte ao chat e avise que terminou.'
[void](Read-Host 'Pressione Enter para fechar esta janela')
