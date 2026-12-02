"""Authorized one-shot Fontconfig resume. Never installs, activates or runs oracle."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import stat
import subprocess
import sys
import time

RECOVERY = Path('/home/adrian/chromapath-meson-recovery-20261014-e3955141dfeb4c1ab4bf0b9827296123')
RECOVERY_SHA = 'f0fabc458cba77967ca45f0732272ac8c2a541d3cc5a15aa5f3cfd6e38a9e0aa'
PREPARE_HELPER_SHA = '3844ee2af0d228d561a6f5e338e4fc58e55c532828f7e9ee0e7e5ea76df02e29'
WORK = Path('/home/adrian/chromapath-native-alignment-20261014')
KIT = Path('/home/adrian/chromapath-native-transfer-20261014-7c63e23efc8644f2843760efd16e5d1e/native-kit')
PROJECT = Path('/home/adrian/chromapath-vm/ChromaPath-validation')


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def require_fresh_outputs(recovery):
    for name in ('resume-started.json', 'resume-build-report.json', 'resume-build.log', 'aom-resume-probe.c', 'aom-resume-probe'):
        p = recovery / name
        if p.exists() or p.is_symlink():
            raise RuntimeError('Preserve existing resume; no overwrite or retry: ' + name)


def check_aom_probe(actual):
    integer, version = actual.strip().split(' ', 1)
    if int(integer) != (3 << 16 | 14 << 8 | 1) or not version.startswith('v3.14.1'):
        raise RuntimeError('Compiled AOM is not 3.14.1')
    return actual.strip()


def check_aom_link(text, archive):
    if str(archive) + '(' not in text or 'aom_codec' not in text:
        raise RuntimeError('No proof compiled AOM participated in final libvips link')


def resume(recovery, authorized, allow_stable_diagnostics):
    if not authorized or not allow_stable_diagnostics:
        raise RuntimeError('Explicit resume and stable diagnostic flag authorization required')
    if sys.platform != 'linux' or platform.machine() != 'x86_64' or os.getuid() != 1000:
        raise RuntimeError('Run in Ubuntu x86_64 as adrian, without sudo')
    import resource
    recovery = recovery.absolute()
    if recovery != RECOVERY or recovery.is_symlink():
        raise RuntimeError('Unexpected recovery directory')
    st = recovery.lstat()
    if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid() or stat.S_IMODE(st.st_mode) != 0o700:
        raise RuntimeError('Recovery must be owned/private')
    require_fresh_outputs(recovery)
    if digest(recovery / 'recovery-report.json') != RECOVERY_SHA or digest(recovery / 'native_meson_recovery.py') != PREPARE_HELPER_SHA:
        raise RuntimeError('Reviewed recovery receipt/helper changed')
    # Import only the already transferred, hash-verified preparation helper.
    sys.path.insert(0, str(recovery))
    from native_meson_recovery import inventory, verify_manifest, verify_fontconfig, json_new, write_new
    recovered = json.loads((recovery / 'recovery-report.json').read_text())
    if recovered['status'] != 'meson_isolated_resume_draft_prepared_build_not_resumed' or recovered['work'] != str(WORK) or recovered['original_kit'] != str(KIT):
        raise RuntimeError('Unexpected recovery state')
    if digest(recovery / 'completed-target-manifest.json') != recovered['target_manifest_sha256']:
        raise RuntimeError('Reviewed target checkpoint manifest changed')
    before = json.loads((recovery / 'completed-target-manifest.json').read_text())
    if inventory(WORK / 'target') != before:
        raise RuntimeError('Previously compiled target changed after recovery')
    draft = recovery / 'recipe-resume-from-fontconfig.sh'
    if digest(draft) != recovered['resume_recipe_sha256']:
        raise RuntimeError('Reviewed resume recipe changed')
    for p in (WORK, KIT, PROJECT):
        if p.is_symlink() or not p.resolve(strict=True).is_relative_to(Path('/home/adrian')):
            raise RuntimeError('Unexpected checkpoint path')
    lock = json.loads((recovery / 'recovery.lock.json').read_text())
    for filename, key in (('prepare-report.json', 'reviewed_prepare_sha256'),
                          ('native-build-report.json', 'failed_build_report_sha256'),
                          ('native-build.log', 'failed_build_log_sha256')):
        if digest(WORK / filename) != lock[key]:
            raise RuntimeError('Old receipt changed: ' + filename)
    verify_manifest(KIT, json.loads((KIT / 'kit-manifest.json').read_text())['files'])
    snapshot = json.loads((PROJECT / 'ubuntu-bundle-manifest.json').read_text())
    verify_manifest(PROJECT, snapshot['files'])
    original_runtime = PROJECT / 'runtime/linux-validation'
    runtime_artifacts = json.loads((original_runtime / 'linux-build.json').read_text())['artifacts']
    verify_manifest(original_runtime, runtime_artifacts)
    prepared = json.loads((WORK / 'prepare-report.json').read_text())
    if digest(WORK / 'prepared-inputs-manifest.json') != prepared['prepared_inputs_manifest_sha256'] or digest(WORK / 'recipe-draft.sh') != prepared['recipe_draft_sha256']:
        raise RuntimeError('Original prepared inputs/draft changed')
    verify_manifest(WORK, json.loads((WORK / 'prepared-inputs-manifest.json').read_text())['files'])
    if digest(WORK / 'packaging/Cargo.lock.aligned') != prepared['cargo_graph']['effective_lock_sha256']:
        raise RuntimeError('Cargo lock changed')
    verify_fontconfig(KIT, WORK)
    for name in ('harfbuzz', 'pixman', 'cairo', 'fribidi', 'pango', 'rsvg', 'cgif', 'uhdr', 'vips', 'freetype-first-pass'):
        p = WORK / 'deps' / name
        if p.exists() or p.is_symlink():
            raise RuntimeError('Downstream stage already exists; do not restart: ' + name)
    cpu = Path('/proc/cpuinfo').read_text()
    if 'sse4_2' not in cpu or 'popcnt' not in cpu:
        raise RuntimeError('CPU does not meet unchanged nehalem flags')
    # KIT was verified above. Preserve original environment/optimization/feature settings.
    sys.path.insert(0, str(KIT))
    from native_prepare import owned_environment, TOOLCHAIN
    env = owned_environment(WORK)
    for key in ('PYTHONPATH', 'PYTHONHOME', 'VIRTUAL_ENV'):
        env.pop(key, None)
    env.update(PYTHONNOUSERSITE='1', PYTHONDONTWRITEBYTECODE='1')
    cargo_c = Path.home() / 'chromapath-build-tools/cargo-c-0.10.10'
    verify_manifest(cargo_c, json.loads((KIT / 'build-tools.lock.json').read_text())['cargo_c']['members'])
    meson = recovery / 'venv/bin/meson'
    env['PATH'] = str(meson.parent) + os.pathsep + str(cargo_c) + os.pathsep + str(WORK / 'recipe-root') + os.pathsep + env['PATH']
    env.update(CHROMAPATH_BUILD_ROOT=str(WORK), CHROMAPATH_KIT=str(KIT),
               CHROMAPATH_PYTHON=sys.executable, CHROMAPATH_RECIPE_REVIEWED='yes', CHROMAPATH_RESUME_REVIEWED='yes',
               PLATFORM='linux-x64', CHOST='x86_64-linux-gnu', FLAGS='-march=nehalem',
               RUSTFLAGS='', PKG_CONFIG=str(WORK / 'recipe-root/x86_64-linux-gnu-pkgconf') + ' --static',
               MESON='--cross-file=' + str(WORK / 'recipe-root/meson.ini'),
               MAKEFLAGS='-j1', CMAKE_BUILD_PARALLEL_LEVEL='1', CARGO_BUILD_JOBS='1',
               DARWIN='', WITHOUT_NEON='', WITHOUT_HIGHWAY='', RUST_TARGET='')
    if subprocess.check_output([str(meson), '--version'], env=env, text=True).strip() != '1.11.0':
        raise RuntimeError('Private Meson version changed')
    if subprocess.check_output(['/usr/bin/meson', '--version'], env=env, text=True).strip() != '1.10.1':
        raise RuntimeError('System Meson changed')
    if Path(shutil.which('meson', path=env['PATH'])).resolve() != meson.resolve():
        raise RuntimeError('Build would not use private Meson')
    subprocess.run(['/bin/bash', '-n', str(draft)], check=True, env=env)
    report = {'status':'resuming', 'linux_executed':True, 'resume_build_executed':False,
              'existing_runtime_changed':False, 'candidate_changed':False, 'serialization_changed':False,
              'oracle_parity_executed':False, 'production_approved':False, 'build_jobs':1,
              'rust_toolchain':TOOLCHAIN, 'meson_version':'1.11.0', 'recovery':str(recovery), 'work':str(WORK),
              'resume_recipe_sha256':digest(draft), 'completed_target_manifest_sha256':digest(recovery / 'completed-target-manifest.json'),
              'effective_cargo_lock_sha256':digest(WORK / 'packaging/Cargo.lock.aligned'),
              'upstream_flags_omitted':['-Zlocation-detail=none', '-Zfmt-debug=none'],
              'compiler_and_host_differ_from_official_Rocky8_bundle':True, 'not_a_Render_deploy_artifact':True,
              'free_disk_bytes_before_resume':shutil.disk_usage(WORK).free}
    # Atomic one-shot marker: another invocation cannot start a second compilation.
    json_new(recovery / 'resume-started.json', {'authorized':True, 'recipe_sha256':digest(draft), 'pid':os.getpid()})
    started = time.monotonic()
    try:
        report['rust_version'] = subprocess.check_output([str(Path.home() / '.cargo/bin/rustc'), '--version'], env=env, text=True).strip()
        report['cc_version'] = subprocess.check_output(['cc','--version'], env=env, text=True).splitlines()[0]
        report['glibc'] = platform.libc_ver()
        command = ['/bin/bash', str(draft)]
        if Path('/usr/bin/time').is_file():
            command = ['/usr/bin/time', '-v', *command]
            report['GNU_time_verbose_in_log'] = True
        with (recovery / 'resume-build.log').open('xb') as log:
            print('Retomando no Fontconfig, um job. Log: ' + str(recovery / 'resume-build.log'), flush=True)
            report['resume_build_executed'] = True
            subprocess.run(command, cwd=WORK, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
        library = WORK / 'target/lib/libvips-cpp.so.8.18.6'
        if library.read_bytes()[:4] != b'\x7fELF':
            raise RuntimeError('Final libvips ELF not produced')
        linked = WORK / 'vips-link.map'
        check_aom_link(linked.read_text(), WORK / 'target/lib/libaom.a')
        aom = WORK / 'target/lib-unfiltered/libaom.a'
        if digest(aom) != before['files']['lib/libaom.a']:
            raise RuntimeError('Previously compiled AOM archive changed')
        probe = recovery / 'aom-resume-probe.c'
        binary = recovery / 'aom-resume-probe'
        write_new(probe, b'#include <stdio.h>\n#include <aom/aom_codec.h>\nint main(void) { printf("%d %s\\n", aom_codec_version(), aom_codec_version_str()); return 0; }\n')
        subprocess.run(['cc', '-I'+str(WORK / 'target/include'), str(probe), str(aom), '-lm', '-lpthread', '-o', str(binary)], env=env, check=True)
        actual = check_aom_probe(subprocess.check_output([str(binary)], env=env, text=True))
        versions = json.loads((WORK / 'target/versions.json').read_text())
        frozen = json.loads((PROJECT / 'src/oracle/provenance.json').read_text())
        if versions != {k:v for k,v in frozen['renderer_versions'].items() if k != 'sharp'}:
            raise RuntimeError('Final native version dictionary differs from frozen Windows')
        verify_manifest(PROJECT, snapshot['files'])
        verify_manifest(original_runtime, runtime_artifacts)
        if digest(WORK / 'native-build-report.json') != lock['failed_build_report_sha256'] or digest(WORK / 'native-build.log') != lock['failed_build_log_sha256']:
            raise RuntimeError('Old failure diagnostics unexpectedly changed')
        bundle = WORK / 'packaging/sharp-libvips-linux-x64.tar.gz'
        report.update(status='native_bundle_built_runtime_not_activated', compiled_aom_probe=actual,
                      compiled_aom_archive_sha256=digest(aom), original_aom_archive_preserved=True,
                      cpp_library_sha256=digest(library), link_map_sha256=digest(linked),
                      native_versions=versions, bundle=str(bundle), bundle_sha256=digest(bundle),
                      snapshot_files_verified=len(snapshot['files']),
                      next_action='Review resume-build-report.json; do not activate runtime or run oracle yet')
    except Exception as error:
        report.update(status='native_resume_stopped', error=str(error),
                      next_action='Send resume-build-report.json and log; no retries, deletions or changes to versions/features')
        raise
    finally:
        report.update(seconds=time.monotonic()-started, free_disk_bytes_after_resume=shutil.disk_usage(WORK).free,
                      max_child_process_rss_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
                      rss_caveat='Maximum individual child RSS, not total concurrent tree RAM')
        json_new(recovery / 'resume-build-report.json', report)
        print(json.dumps({'status':report['status'], 'report':str(recovery / 'resume-build-report.json')}, indent=2), flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--recovery', type=Path, required=True)
    p.add_argument('--authorize-resume', action='store_true')
    p.add_argument('--allow-stable-diagnostic-flags', action='store_true')
    args = p.parse_args()
    resume(args.recovery, args.authorize_resume, args.allow_stable_diagnostic_flags)
