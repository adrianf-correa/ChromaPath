[CmdletBinding()]
param([switch]$CheckOnly, [switch]$ResumeFromFontconfig)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
Import-Module (Join-Path $PSScriptRoot 'guest_secret_pipe.psm1') -Force
$taskProject = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$taskVBox = 'C:\Program Files\Oracle\VirtualBox\VBoxManage.exe'
$taskVm = 'c12f6baf-5c17-4498-99eb-b48344edf250'
$taskGuestProject = '/home/adrian/chromapath-vm/ChromaPath-validation'
$taskPython = $taskGuestProject + '/.venv-linux/bin/python'
$taskWork = '/home/adrian/chromapath-native-alignment-20261014'
$taskKit = '/home/adrian/chromapath-native-transfer-20261014-7c63e23efc8644f2843760efd16e5d1e/native-kit'
$taskPreparedOut = Join-Path $taskProject 'outputs\backend-investigation\ubuntu-vm\guest-preparation-20261014-7c63e23efc8644f2843760efd16e5d1e'
$taskPrepareHash = '17266ed3df74234066fcd61dfc54ce2e610b8b4ceded1d7bfcadc85f9d678ccb'
if ((Get-FileHash -LiteralPath (Join-Path $taskPreparedOut 'prepare-report.json') -Algorithm SHA256).Hash.ToLowerInvariant() -ne $taskPrepareHash) { throw 'Reviewed preparation report changed.' }
$taskPrepared = Get-Content -LiteralPath (Join-Path $taskPreparedOut 'prepare-report.json') -Raw | ConvertFrom-Json
if ($taskPrepared.status -ne 'inputs_prepared_build_not_started' -or $taskPrepared.scratch -ne $taskWork) { throw 'Valid preparation required.' }
$taskResultRoot=$taskWork
$taskLogName='native-build.log'
$taskReportName='native-build-report.json'
$taskLauncher=$taskKit+'/native_build.py'
$taskRecovery='/home/adrian/chromapath-meson-recovery-20261014-e3955141dfeb4c1ab4bf0b9827296123'
$taskResumeSource=Join-Path $PSScriptRoot 'native_resume.py'
$taskRecoveryHash='f0fabc458cba77967ca45f0732272ac8c2a541d3cc5a15aa5f3cfd6e38a9e0aa'
if ($ResumeFromFontconfig) {
    $taskRecoveryReport=Join-Path $taskProject 'outputs\backend-investigation\ubuntu-vm\guest-meson-recovery-20261014-e3955141dfeb4c1ab4bf0b9827296123\recovery-report.json'
    if ((Get-FileHash -LiteralPath $taskRecoveryReport -Algorithm SHA256).Hash.ToLowerInvariant() -ne $taskRecoveryHash) { throw 'Reviewed recovery changed.' }
    if (-not (Test-Path -LiteralPath $taskResumeSource)) { throw 'Resume launcher missing.' }
    $taskResultRoot=$taskRecovery
    $taskLogName='resume-build.log'
    $taskReportName='resume-build-report.json'
    $taskLauncher=$taskRecovery+'/native_resume.py'
}
if ($CheckOnly) {
    Write-Output 'Build controller and reviewed local preparation checked. No authentication or guest execution.'
    exit
}

$taskOutputPrefix=if ($ResumeFromFontconfig) { 'guest-resume-build-20261014-' } else { 'guest-build-20261014-' }
$taskOut = Join-Path $taskProject ('outputs\backend-investigation\ubuntu-vm\'+$taskOutputPrefix+[guid]::NewGuid().ToString('N'))
[void][IO.Directory]::CreateDirectory($taskOut)
$taskSecure = $null
$taskReceipt = [ordered]@{
    status='awaiting_local_password'; vm_uuid=$taskVm; guest_work=$taskWork; guest_kit=$taskKit;
    build_authorized=$true; stable_diagnostic_flags_omission_authorized=$true;
    build_jobs=1; runtime_activation_authorized=$false; oracle_execution_authorized=$false;
    password_file_created=$false; steps=@()
    resume_from_fontconfig=[bool]$ResumeFromFontconfig; guest_results=$taskResultRoot;
    guest_log=$taskLogName; guest_report=$taskReportName
}

function Save-BuildReceipt {
    [IO.File]::WriteAllText((Join-Path $taskOut 'controller-report.json'), ($taskReceipt | ConvertTo-Json -Depth 14), [Text.UTF8Encoding]::new($false))
}
function Invoke-BuildGuest {
    param([string]$Name, [string]$Executable, [string[]]$GuestArguments, [int]$Limit=45000, [switch]$AllowFailure, [scriptblock]$TaskProgressCallback)
    Write-Host ('Etapa: ' + $Name) -ForegroundColor Cyan
    $taskReceipt['status'] = $Name
    Save-BuildReceipt
    $taskGuestCommand = @(
        'guestcontrol', $taskVm, 'run', '--exe', $Executable, '--username', 'adrian', '--passwordfile', 'stdin',
        '--cwd', '/home/adrian', '--timeout', [string]($Limit-5000), '--wait-stdout', '--wait-stderr', '--'
    ) + $GuestArguments
    $taskResult = Invoke-GuestSecretPipe -Executable $taskVBox -Secret $taskSecure -TimeoutMilliseconds $Limit -PreserveProgramOutput -TaskProgressCallback $TaskProgressCallback -Arguments $taskGuestCommand
    $taskReceipt['steps'] += @([ordered]@{name=$Name; exit_code=$taskResult.ExitCode})
    Save-BuildReceipt
    if ($taskResult.ExitCode -ne 0 -and -not $AllowFailure) {
        [IO.File]::WriteAllText((Join-Path $taskOut ($Name + '-error.txt')), $taskResult.Error, [Text.UTF8Encoding]::new($false))
        throw 'Guest operation stopped. No retry authorized.'
    }
    return $taskResult
}

$taskPreflightCode = @'
import hashlib, json, os, pwd, shutil, stat, sys
from pathlib import Path
assert os.getuid() == 1000 and pwd.getpwuid(os.getuid()).pw_name == 'adrian'
work, kit = map(Path, sys.argv[1:3])
assert str(work) == '/home/adrian/chromapath-native-alignment-20261014'
assert str(kit) == '/home/adrian/chromapath-native-transfer-20261014-7c63e23efc8644f2843760efd16e5d1e/native-kit'
s = work.lstat()
assert stat.S_ISDIR(s.st_mode) and s.st_uid == os.getuid() and stat.S_IMODE(s.st_mode) == 0o700
assert not kit.is_symlink()
assert hashlib.sha256((work / 'prepare-report.json').read_bytes()).hexdigest() == sys.argv[3]
prepared = json.loads((work / 'prepare-report.json').read_text())
assert prepared['status'] == 'inputs_prepared_build_not_started'
for name in ('deps', 'target', 'native-build-report.json', 'native-build.log'):
    p = work / name
    assert not p.exists() and not p.is_symlink(), 'STOP: preserve existing build: ' + name
manifest = json.loads((kit / 'kit-manifest.json').read_text())
assert hashlib.sha256((kit / 'native_build.py').read_bytes()).hexdigest() == manifest['files']['native_build.py']
print('CHROMAPATH_BUILD_PREFLIGHT_V1=' + json.dumps({'uid':os.getuid(), 'work':str(work), 'free_disk_bytes':shutil.disk_usage(work).free, 'build_already_exists':False}))
'@
$taskProgressCode = @'
import json, shutil, sys
from pathlib import Path
work = Path(sys.argv[1])
root = Path(sys.argv[2])
assert str(work) == '/home/adrian/chromapath-native-alignment-20261014'
assert str(root) in ('/home/adrian/chromapath-native-alignment-20261014', '/home/adrian/chromapath-meson-recovery-20261014-e3955141dfeb4c1ab4bf0b9827296123')
assert sys.argv[3] in ('native-build.log', 'resume-build.log') and sys.argv[4] in ('native-build-report.json', 'resume-build-report.json')
log = root / sys.argv[3]
data = {'log_exists':log.is_file(), 'free_disk_bytes':shutil.disk_usage(work).free}
if log.is_file():
    assert not log.is_symlink()
    with log.open('rb') as f:
        f.seek(max(0, log.stat().st_size - 8192))
        data['log_tail'] = f.read(8192).decode('utf-8', errors='replace').splitlines()[-12:]
    data['log_bytes'] = log.stat().st_size
report = root / sys.argv[4]
if report.is_file():
    data['final_status'] = json.loads(report.read_text())['status']
print('CHROMAPATH_BUILD_PROGRESS_V1=' + json.dumps(data))
'@
$taskReceiveDigestCode = @'
import hashlib, json, os, stat, sys
from pathlib import Path
p = Path(sys.argv[1])
root = Path(sys.argv[2])
assert str(root) in ('/home/adrian/chromapath-native-alignment-20261014', '/home/adrian/chromapath-meson-recovery-20261014-e3955141dfeb4c1ab4bf0b9827296123')
assert p.parent == root and p.name in ('native-build-report.json', 'native-build.log', 'resume-build-report.json', 'resume-build.log', 'native_resume.py')
s = p.lstat()
assert os.getuid() == 1000 and s.st_uid == os.getuid() and stat.S_ISREG(s.st_mode)
h = hashlib.sha256()
with p.open('rb') as f:
    while chunk := f.read(1024 * 1024):
        h.update(chunk)
print('CHROMAPATH_BUILD_FILE_V1=' + json.dumps({'bytes':s.st_size, 'sha256':h.hexdigest()}))
'@

function Receive-BuildFile {
    param([string]$Name)
    $taskGuestFile = $taskResultRoot + '/' + $Name
    $taskCheck = Invoke-BuildGuest -Name ('check-' + $Name) -Executable '/usr/bin/test' -GuestArguments @('-f', $taskGuestFile) -AllowFailure
    if ($taskCheck.ExitCode -ne 0) { return $false }
    $taskDigestCall = Invoke-BuildGuest -Name ('digest-' + $Name) -Executable $taskPython -GuestArguments @('-B', '-c', $taskReceiveDigestCode, $taskGuestFile, $taskResultRoot)
    if ($taskDigestCall.Output -notmatch '(?m)^CHROMAPATH_BUILD_FILE_V1=(.+)$') { throw 'Digest marker missing.' }
    $taskDigest = $Matches[1] | ConvertFrom-Json
    $taskHostFile = Join-Path $taskOut $Name
    if ([IO.Path]::GetDirectoryName($taskHostFile) -ne $taskOut -or (Test-Path -LiteralPath $taskHostFile)) { throw 'Destination must be new.' }
    $taskCopy = Invoke-GuestSecretPipe -Executable $taskVBox -Secret $taskSecure -TimeoutMilliseconds 180000 -PreserveProgramOutput -Arguments @(
        'guestcontrol', $taskVm, 'copyfrom', '--username', 'adrian', '--passwordfile', 'stdin', $taskGuestFile, $taskHostFile
    )
    if ($taskCopy.ExitCode -ne 0) {
        [IO.File]::WriteAllText((Join-Path $taskOut ($Name + '-copy-error.txt')), $taskCopy.Error, [Text.UTF8Encoding]::new($false))
        throw 'Report copy stopped.'
    }
    if ((Get-Item -LiteralPath $taskHostFile).Length -ne $taskDigest.bytes -or (Get-FileHash -LiteralPath $taskHostFile -Algorithm SHA256).Hash.ToLowerInvariant() -ne $taskDigest.sha256) { throw 'Received report differs; preserve and stop.' }
    $taskReceipt['steps'] += @([ordered]@{name=('received-byte-exact-' + $Name); bytes=$taskDigest.bytes; sha256=$taskDigest.sha256})
    Save-BuildReceipt
    return $true
}

try {
    Save-BuildReceipt
    $Host.UI.RawUI.WindowTitle = if ($ResumeFromFontconfig) { 'ChromaPath - retomar compilacao Ubuntu' } else { 'ChromaPath - compilacao isolada Ubuntu' }
    Write-Host 'CHROMAPATH - COMPILAÇÃO ISOLADA AUTORIZADA' -ForegroundColor Cyan
    if ($ResumeFromFontconfig) { Write-Host 'RETOMADA desde Fontconfig com Meson privado; etapas concluídas não serão refeitas.' -ForegroundColor Cyan }
    Write-Host 'Digite a senha localmente. Não será salva.'
    Write-Host 'Rust 1.92 já instalado; um job; sem instalação, ativação ou oracle.'
    Write-Host 'Mantenha esta janela e a VM abertas. O andamento aparecerá periodicamente.'
    Write-Host 'Não execute o launcher em outra janela nem repita o preparo.'
    $taskSecure = Read-Host 'Senha do Ubuntu/adrian' -AsSecureString
    if ($ResumeFromFontconfig) {
        $taskPreflightCode=@'
import hashlib, json, os, stat, sys
from pathlib import Path
assert os.getuid() == 1000
root = Path(sys.argv[1])
assert str(root) == '/home/adrian/chromapath-meson-recovery-20261014-e3955141dfeb4c1ab4bf0b9827296123'
s = root.lstat()
assert stat.S_ISDIR(s.st_mode) and s.st_uid == 1000 and stat.S_IMODE(s.st_mode) == 0o700
assert hashlib.sha256((root / 'recovery-report.json').read_bytes()).hexdigest() == sys.argv[2]
for name in ('native_resume.py', 'resume-started.json', 'resume-build-report.json', 'resume-build.log', 'aom-resume-probe.c', 'aom-resume-probe'):
    p = root / name
    assert not p.exists() and not p.is_symlink(), 'STOP: preserve existing resume: ' + name
print('CHROMAPATH_BUILD_PREFLIGHT_V1=' + json.dumps({'uid':1000, 'recovery':str(root), 'resume_already_exists':False}))
'@
        $taskPreflightArgs=@('-B','-c',$taskPreflightCode,$taskRecovery,$taskRecoveryHash)
    } else { $taskPreflightArgs=@('-B','-c',$taskPreflightCode,$taskWork,$taskKit,$taskPrepareHash) }
    $taskPreflight = Invoke-BuildGuest -Name 'read-only-build-preflight' -Executable $taskPython -GuestArguments $taskPreflightArgs
    if ($taskPreflight.Output -notmatch '(?m)^CHROMAPATH_BUILD_PREFLIGHT_V1=(.+)$') { throw 'Preflight marker missing.' }
    $taskReceipt['preflight'] = $Matches[1] | ConvertFrom-Json
    if ($ResumeFromFontconfig) {
        $taskSourceHash=(Get-FileHash -LiteralPath $taskResumeSource -Algorithm SHA256).Hash.ToLowerInvariant()
        $taskSourceBytes=(Get-Item -LiteralPath $taskResumeSource).Length
        Write-Host 'Transferindo somente o novo launcher para arquivo ausente na pasta privada.'
        $taskCopy=Invoke-GuestSecretPipe -Executable $taskVBox -Secret $taskSecure -TimeoutMilliseconds 45000 -PreserveProgramOutput -Arguments @(
            'guestcontrol',$taskVm,'copyto','--username','adrian','--passwordfile','stdin',$taskResumeSource,$taskLauncher
        )
        if ($taskCopy.ExitCode -ne 0) { throw 'Resume launcher transfer failed.' }
        $taskDigestCall=Invoke-BuildGuest -Name 'verify-new-resume-launcher' -Executable $taskPython -GuestArguments @('-B','-c',$taskReceiveDigestCode,$taskLauncher,$taskResultRoot)
        if ($taskDigestCall.Output -notmatch '(?m)^CHROMAPATH_BUILD_FILE_V1=(.+)$') { throw 'Launcher digest missing.' }
        $taskDigest=$Matches[1] | ConvertFrom-Json
        if ($taskDigest.bytes -ne $taskSourceBytes -or $taskDigest.sha256 -ne $taskSourceHash) { throw 'Resume launcher integrity mismatch.' }
        $taskReceipt['resume_launcher_sha256']=$taskSourceHash
        Save-BuildReceipt
    }
    $taskPulse = {
        param($taskElapsedMs)
        $taskPeek = Invoke-GuestSecretPipe -Executable $taskVBox -Secret $taskSecure -TimeoutMilliseconds 15000 -PreserveProgramOutput -Arguments @(
            'guestcontrol', $taskVm, 'run', '--exe', $taskPython, '--username', 'adrian', '--passwordfile', 'stdin',
            '--cwd', '/home/adrian', '--timeout', '10000', '--wait-stdout', '--wait-stderr', '--', '-B', '-c', $taskProgressCode, $taskWork, $taskResultRoot, $taskLogName, $taskReportName
        )
        $taskReceipt['elapsed_seconds'] = [math]::Round($taskElapsedMs / 1000)
        if ($taskPeek.ExitCode -eq 0 -and $taskPeek.Output -match '(?m)^CHROMAPATH_BUILD_PROGRESS_V1=(.+)$') {
            $taskProgress = $Matches[1] | ConvertFrom-Json
            $taskReceipt['latest_progress'] = $taskProgress
            Write-Host ('Andamento: ' + $taskReceipt.elapsed_seconds + ' s; espaço livre: ' + [math]::Round($taskProgress.free_disk_bytes/1GB,2) + ' GiB.')
            if ($taskProgress.log_exists -and $taskProgress.log_tail.Count -gt 0) { Write-Host $taskProgress.log_tail[-1] }
        } else {
            Write-Host 'Consulta de andamento indisponível; não será feita outra compilação.' -ForegroundColor Yellow
        }
        Save-BuildReceipt
    }
    $taskBuildArgs=if ($ResumeFromFontconfig) {
        @('-B',$taskLauncher,'--recovery',$taskRecovery,'--authorize-resume','--allow-stable-diagnostic-flags')
    } else { @('-B',$taskLauncher,'--work',$taskWork,'--allow-stable-diagnostic-flags') }
    $taskBuild = Invoke-BuildGuest -Name 'authorized-isolated-native-build' -Executable $taskPython -GuestArguments $taskBuildArgs -Limit 86400000 -AllowFailure -TaskProgressCallback $taskPulse
    $taskReceipt['build_command_exit_code'] = $taskBuild.ExitCode
    [IO.File]::WriteAllText((Join-Path $taskOut 'launcher-stdout.txt'),$taskBuild.Output,[Text.UTF8Encoding]::new($false))
    [IO.File]::WriteAllText((Join-Path $taskOut 'launcher-stderr.txt'),$taskBuild.Error,[Text.UTF8Encoding]::new($false))
    $taskHasReport = Receive-BuildFile -Name $taskReportName
    [void](Receive-BuildFile -Name $taskLogName)
    if ($taskHasReport) {
        $taskReport = Get-Content -LiteralPath (Join-Path $taskOut $taskReportName) -Raw | ConvertFrom-Json
        $taskReceipt['native_build_status'] = $taskReport.status
        if ($taskBuild.ExitCode -eq 0 -and $taskReport.status -eq 'native_bundle_built_runtime_not_activated') {
            $taskReceipt['status'] = 'native_build_completed_reports_received_runtime_not_activated'
            Write-Host 'COMPILAÇÃO CONCLUÍDA. Runtime não ativado; oracle não executado.' -ForegroundColor Green
        } else {
            $taskReceipt['status'] = 'native_build_stopped_reports_received_no_retry'
            Write-Host 'COMPILAÇÃO PAROU. Relatórios recebidos; nenhuma correção automática.' -ForegroundColor Yellow
        }
    } else {
        $taskReceipt['status'] = 'build_command_finished_without_native_report'
        Write-Host 'Comando terminou sem relatório nativo; diagnósticos preservados. Não repetir.' -ForegroundColor Yellow
    }
} catch {
    $taskPublicId = [string]$_.FullyQualifiedErrorId
    if ($taskPublicId -notmatch '^[a-zA-Z0-9_,.:-]{1,200}$') { $taskPublicId = 'redacted_error_identifier' }
    $taskReceipt['controller_error'] = @{id=$taskPublicId; type=$_.Exception.GetType().FullName; category=[string]$_.CategoryInfo.Category; line=$_.InvocationInfo.ScriptLineNumber}
    $taskReceipt['failed_at'] = $taskReceipt.status
    $taskReceipt['status'] = 'build_controller_stopped_no_retry'
    Write-Host 'ETAPA INTERROMPIDA. Não reiniciei, instalei ou alterei o runtime.' -ForegroundColor Yellow
} finally {
    if ($null -ne $taskSecure) { $taskSecure.Dispose(); $taskSecure=$null }
    Save-BuildReceipt
}
Write-Host ('Relatórios sem senha: ' + $taskOut)
Write-Host 'Volte ao chat e avise quando terminar.'
[void](Read-Host 'Pressione Enter para fechar')
