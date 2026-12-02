[CmdletBinding()]
param([switch]$CheckOnly)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
Import-Module (Join-Path $PSScriptRoot 'guest_secret_pipe.psm1') -Force
$taskProject=Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$taskVBox='C:\Program Files\Oracle\VirtualBox\VBoxManage.exe'
$taskVm='c12f6baf-5c17-4498-99eb-b48344edf250'
$taskPython='/home/adrian/chromapath-vm/ChromaPath-validation/.venv-linux/bin/python'
$taskLock=Join-Path $taskProject 'deploy\ubuntu-meson-recovery.lock.json'
$taskLockData=Get-Content -LiteralPath $taskLock -Raw | ConvertFrom-Json
$taskWheel=Join-Path $taskProject ('outputs\backend-investigation\ubuntu-vm\meson-recovery-20261014\'+$taskLockData.meson.filename)
$taskScript=Join-Path $PSScriptRoot 'native_meson_recovery.py'
if ((Get-FileHash -LiteralPath $taskWheel -Algorithm SHA256).Hash.ToLowerInvariant() -ne $taskLockData.meson.sha256 -or (Get-Item -LiteralPath $taskWheel).Length -ne $taskLockData.meson.bytes) { throw 'Pinned Meson wheel differs.' }
if ($CheckOnly) { Write-Output 'Private Meson recovery controller checked; no guest access or installation.'; exit }
$taskNonce=[guid]::NewGuid().ToString('N')
$taskRecovery='/home/adrian/chromapath-meson-recovery-20261014-'+$taskNonce
$taskOut=Join-Path $taskProject ('outputs\backend-investigation\ubuntu-vm\guest-meson-recovery-20261014-'+$taskNonce)
[void][IO.Directory]::CreateDirectory($taskOut)
$taskSecure=$null
$taskReceipt=[ordered]@{status='awaiting_local_password'; guest_recovery=$taskRecovery; meson_version='1.11.0'; prepare_only=$true; resume_build_executed=$false; runtime_activation_authorized=$false; oracle_execution_authorized=$false; password_file_created=$false; steps=@()}
function Save-RecoveryReceipt { [IO.File]::WriteAllText((Join-Path $taskOut 'controller-report.json'),($taskReceipt | ConvertTo-Json -Depth 12),[Text.UTF8Encoding]::new($false)) }
function Invoke-RecoveryCall {
    param([string]$Name,[string[]]$TaskArguments,[int]$Limit=45000,[switch]$AllowFailure)
    $taskReceipt['status']=$Name; Save-RecoveryReceipt
    Write-Host ('Etapa: '+$Name) -ForegroundColor Cyan
    $taskResult=Invoke-GuestSecretPipe -Executable $taskVBox -Arguments $TaskArguments -Secret $taskSecure -TimeoutMilliseconds $Limit -PreserveProgramOutput
    $taskReceipt['steps']+=@([ordered]@{name=$Name;exit_code=$taskResult.ExitCode}); Save-RecoveryReceipt
    if ($taskResult.ExitCode -ne 0 -and -not $AllowFailure) {
        [IO.File]::WriteAllText((Join-Path $taskOut ($Name+'-error.txt')),$taskResult.Error,[Text.UTF8Encoding]::new($false))
        throw 'Guest recovery stopped; no automatic repair or retry.'
    }
    return $taskResult
}
function Invoke-RecoveryPython {
    param([string]$Name,[string[]]$GuestArguments,[int]$Limit=45000,[switch]$AllowFailure)
    $taskCommand=@('guestcontrol',$taskVm,'run','--exe',$taskPython,'--username','adrian','--passwordfile','stdin','--cwd','/home/adrian','--timeout',[string]($Limit-5000),'--wait-stdout','--wait-stderr','--')+$GuestArguments
    return Invoke-RecoveryCall -Name $Name -TaskArguments $taskCommand -Limit $Limit -AllowFailure:$AllowFailure
}
$taskMkdirCode=@'
import os, stat, sys
from pathlib import Path
assert os.getuid() == 1000
p = Path(sys.argv[1])
assert p.parent == Path('/home/adrian') and p.name.startswith('chromapath-meson-recovery-20261014-')
p.mkdir(mode=0o700)
assert stat.S_IMODE(p.stat().st_mode) == 0o700
print('NEW_PRIVATE_RECOVERY_OK')
'@
$taskGuardCode=@'
import os, stat, sys
from pathlib import Path
p = Path(sys.argv[1])
s = p.parent.lstat()
assert os.getuid() == s.st_uid == 1000 and stat.S_IMODE(s.st_mode) == 0o700 and stat.S_ISDIR(s.st_mode)
assert p.parent.parent == Path('/home/adrian') and p.parent.name.startswith('chromapath-meson-recovery-20261014-')
assert p.name in ('recovery.lock.json', 'native_meson_recovery.py', 'meson-1.11.0-py3-none-any.whl')
assert not p.exists() and not p.is_symlink()
print('PRIVATE_NEW_DESTINATION_OK')
'@
$taskDigestCode=@'
import hashlib, json, os, stat, sys
from pathlib import Path
p = Path(sys.argv[1])
s = p.lstat()
assert os.getuid() == s.st_uid == 1000 and stat.S_ISREG(s.st_mode)
assert p.parent.parent == Path('/home/adrian') and p.parent.name.startswith('chromapath-meson-recovery-20261014-')
h = hashlib.sha256()
with p.open('rb') as f:
    while chunk := f.read(1024 * 1024):
        h.update(chunk)
print('RECOVERY_FILE_DIGEST=' + json.dumps({'bytes':s.st_size,'sha256':h.hexdigest()}))
'@
function Get-RecoveryDigest {
    param([string]$GuestFile)
    $taskCall=Invoke-RecoveryPython -Name ('digest-'+[IO.Path]::GetFileName($GuestFile)) -GuestArguments @('-B','-c',$taskDigestCode,$GuestFile)
    if ($taskCall.Output -notmatch '(?m)^RECOVERY_FILE_DIGEST=(.+)$') { throw 'Guest digest missing.' }
    return $Matches[1] | ConvertFrom-Json
}
function Receive-RecoveryFile {
    param([string]$Name)
    $taskGuestFile=$taskRecovery+'/'+$Name
    $taskDigest=Get-RecoveryDigest -GuestFile $taskGuestFile
    $taskDestination=Join-Path $taskOut $Name
    if ([IO.Path]::GetDirectoryName($taskDestination) -ne $taskOut -or (Test-Path -LiteralPath $taskDestination)) { throw 'Preserve existing host file.' }
    [void](Invoke-RecoveryCall -Name ('receive-'+$Name) -TaskArguments @('guestcontrol',$taskVm,'copyfrom','--username','adrian','--passwordfile','stdin',$taskGuestFile,$taskDestination))
    if ((Get-Item -LiteralPath $taskDestination).Length -ne $taskDigest.bytes -or (Get-FileHash -LiteralPath $taskDestination -Algorithm SHA256).Hash.ToLowerInvariant() -ne $taskDigest.sha256) { throw 'Report integrity mismatch.' }
    $taskReceipt['steps']+=@([ordered]@{name=('verified-received-'+$Name);bytes=$taskDigest.bytes;sha256=$taskDigest.sha256}); Save-RecoveryReceipt
}
try {
    Save-RecoveryReceipt
    $Host.UI.RawUI.WindowTitle='ChromaPath - preparar Meson isolado'
    Write-Host 'CHROMAPATH - MESON ISOLADO E VERIFICAÇÃO DA RETOMADA' -ForegroundColor Cyan
    Write-Host 'Prepara somente Meson 1.11.0 privado e roteiro bloqueado de retomada.'
    Write-Host 'Não atualiza o sistema, não recompila, não ativa runtime e não roda oracle.'
    Write-Host 'Digite a senha localmente; não será salva.'
    $taskSecure=Read-Host 'Senha do Ubuntu/adrian' -AsSecureString
    $taskMkdir=Invoke-RecoveryPython -Name 'create-new-private-recovery' -GuestArguments @('-B','-c',$taskMkdirCode,$taskRecovery)
    if ($taskMkdir.Output -notmatch '(?m)^NEW_PRIVATE_RECOVERY_OK\s*$') { throw 'Private directory not confirmed.' }
    foreach ($taskPair in @(@($taskLock,'recovery.lock.json'),@($taskScript,'native_meson_recovery.py'),@($taskWheel,$taskLockData.meson.filename))) {
        $taskSource=$taskPair[0]; $taskName=$taskPair[1]; $taskDestination=$taskRecovery+'/'+$taskName
        $taskGuard=Invoke-RecoveryPython -Name ('guard-'+$taskName) -GuestArguments @('-B','-c',$taskGuardCode,$taskDestination)
        if ($taskGuard.Output -notmatch '(?m)^PRIVATE_NEW_DESTINATION_OK\s*$') { throw 'New destination not confirmed.' }
        $taskHash=(Get-FileHash -LiteralPath $taskSource -Algorithm SHA256).Hash.ToLowerInvariant()
        $taskBytes=(Get-Item -LiteralPath $taskSource).Length
        [void](Invoke-RecoveryCall -Name ('transfer-'+$taskName) -TaskArguments @('guestcontrol',$taskVm,'copyto','--username','adrian','--passwordfile','stdin',$taskSource,$taskDestination))
        $taskActual=Get-RecoveryDigest -GuestFile $taskDestination
        if ($taskActual.bytes -ne $taskBytes -or $taskActual.sha256 -ne $taskHash) { throw 'Transferred input differs; no execution allowed.' }
        $taskReceipt['steps']+=@([ordered]@{name=('verified-input-'+$taskName);bytes=$taskBytes;sha256=$taskHash})
    }
    $taskPrepare=Invoke-RecoveryPython -Name 'prepare-isolated-meson-and-resume-draft' -GuestArguments @('-B',($taskRecovery+'/native_meson_recovery.py'),'--recovery',$taskRecovery) -Limit 300000 -AllowFailure
    $taskReceipt['preparation_exit_code']=$taskPrepare.ExitCode
    [IO.File]::WriteAllText((Join-Path $taskOut 'preparation-stdout.txt'),$taskPrepare.Output,[Text.UTF8Encoding]::new($false))
    [IO.File]::WriteAllText((Join-Path $taskOut 'preparation-stderr.txt'),$taskPrepare.Error,[Text.UTF8Encoding]::new($false))
    if ($taskPrepare.ExitCode -ne 0) { throw 'Private tool preparation stopped; preserve folder.' }
    foreach ($taskName in @('recovery-report.json','completed-target-manifest.json','recipe-resume-from-fontconfig.sh')) { Receive-RecoveryFile -Name $taskName }
    $taskReport=Get-Content -LiteralPath (Join-Path $taskOut 'recovery-report.json') -Raw | ConvertFrom-Json
    if ($taskReport.status -ne 'meson_isolated_resume_draft_prepared_build_not_resumed' -or $taskReport.resume_build_executed -or $taskReport.existing_runtime_changed) { throw 'Unexpected recovery outcome.' }
    $taskReceipt['status']='meson_private_prepared_reports_received_build_not_resumed'
    Write-Host 'MESON ISOLADO PRONTO. Artefatos anteriores intactos; compilação não retomada.' -ForegroundColor Green
} catch {
    $taskPublicId=[string]$_.FullyQualifiedErrorId
    if ($taskPublicId -notmatch '^[a-zA-Z0-9_,.:-]{1,200}$') { $taskPublicId='redacted_error_identifier' }
    $taskReceipt['controller_error']=@{id=$taskPublicId;type=$_.Exception.GetType().FullName;category=[string]$_.CategoryInfo.Category;line=$_.InvocationInfo.ScriptLineNumber}
    $taskReceipt['failed_at']=$taskReceipt.status; $taskReceipt['status']='recovery_preparation_stopped_no_retry'
    Write-Host 'PREPARO PAROU. Não reinstalei, apaguei nem recompilei nada.' -ForegroundColor Yellow
} finally {
    if ($null -ne $taskSecure) { $taskSecure.Dispose(); $taskSecure=$null }
    Save-RecoveryReceipt
}
Write-Host ('Relatórios sem senha: '+$taskOut)
Write-Host 'Volte ao chat e avise quando terminar.'
[void](Read-Host 'Pressione Enter para fechar')
