"""Prepare a private Meson and a guarded resume draft; NEVER compile or activate."""
import argparse
import base64
import csv
from email.parser import Parser
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import stat
import subprocess
import sys
import tarfile
import venv
import zipfile


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def write_new(path, data):
    with Path(path).open('xb') as f:
        f.write(data)


def json_new(path, data):
    write_new(path, (json.dumps(data, indent=2) + '\n').encode())


def verify_manifest(root, files):
    for name, expected in files.items():
        p = PurePosixPath(name)
        if p.is_absolute() or '..' in p.parts or '\\' in name:
            raise RuntimeError('Unsafe manifest path: ' + name)
        f = root.joinpath(*p.parts)
        if not f.resolve(strict=True).is_relative_to(root.resolve(strict=True)) or digest(f) != expected:
            raise RuntimeError('Manifest changed: ' + name)


def validate_wheel(wheel, pin):
    if wheel.stat().st_size != pin['bytes'] or digest(wheel) != pin['sha256']:
        raise RuntimeError('Official wheel size/hash mismatch')
    with zipfile.ZipFile(wheel) as z:
        entries = z.infolist()
        if len({i.filename for i in entries}) != len(entries):
            raise RuntimeError('Duplicate wheel paths')
        for i in entries:
            p = PurePosixPath(i.filename)
            if p.is_absolute() or '..' in p.parts or '\\' in i.filename or not p.parts:
                raise RuntimeError('Unsafe wheel path')
            if p.parts[0] not in ('mesonbuild', 'meson-1.11.0.dist-info', 'meson-1.11.0.data'):
                raise RuntimeError('Unexpected wheel root')
            if stat.S_ISLNK(i.external_attr >> 16):
                raise RuntimeError('Wheel links refused')
        meta = Parser().parsestr(z.read('meson-1.11.0.dist-info/METADATA').decode())
        if meta['Name'] != 'meson' or meta['Version'] != '1.11.0' or meta['Requires-Python'] != '>=3.7':
            raise RuntimeError('Unexpected wheel metadata')
        if any('extra ==' not in x for x in meta.get_all('Requires-Dist', [])):
            raise RuntimeError('Unexpected mandatory Meson dependency')
        if 'Tag: py3-none-any' not in z.read('meson-1.11.0.dist-info/WHEEL').decode():
            raise RuntimeError('Incompatible wheel')
        rows = list(csv.reader(io.StringIO(z.read('meson-1.11.0.dist-info/RECORD').decode())))
        if {row[0] for row in rows} != set(z.namelist()):
            raise RuntimeError('Incomplete wheel RECORD')
        for name, expected, size in rows:
            if not expected and name.endswith('/RECORD'):
                continue
            b = z.read(name)
            actual = base64.urlsafe_b64encode(hashlib.sha256(b).digest()).rstrip(b'=').decode()
            if expected != 'sha256=' + actual or int(size) != len(b):
                raise RuntimeError('Wheel RECORD mismatch: ' + name)
    return len(entries)


def resume_recipe(recipe):
    """Copy original environment + function + unchanged suffix, skipping completed stages."""
    anchors = ('mkdir ${DEPS}/zlib-ng\n', 'build_freetype() {\n',
               '}\nbuild_freetype -Dharfbuzz=disabled\n', 'mkdir ${DEPS}/fontconfig\n',
               'mkdir ${DEPS}/harfbuzz\n')
    if any(recipe.count(x) != 1 for x in anchors):
        raise RuntimeError('Recipe checkpoint anchors changed')
    pre = recipe[:recipe.index(anchors[0])]
    for x in ('mkdir ${DEPS}\n', 'mkdir ${TARGET}\n'):
        if pre.count(x) != 1:
            raise RuntimeError('Unexpected directory creation preamble')
        pre = pre.replace(x, 'test -d ' + x.removeprefix('mkdir '))
    function_start = recipe.index(anchors[1])
    function_end = recipe.index(anchors[2], function_start) + 2
    function = recipe[function_start:function_end]
    font_start = recipe.index(anchors[3])
    setup = recipe.index('meson setup _build ', font_start)
    font_end = recipe.index(anchors[4], setup)
    font = recipe[setup:font_end]
    if font.count('_build') != 3:
        raise RuntimeError('Unexpected Fontconfig setup/compile/install structure')
    font = font.replace('_build', '_build-meson-1.11.0')
    guard = '\nif [ "${CHROMAPATH_RESUME_REVIEWED:-}" != "yes" ]; then\n  echo "STOP: resume draft requires a reviewed launcher" >&2\n  exit 2\nfi\n'
    result = pre.replace('set -eo pipefail\n', 'set -eo pipefail\n' + guard, 1)
    result += '\n' + function + '\ncd "${DEPS}/fontconfig"\n' + font + recipe[font_end:]
    if 'rm -rf' in result or 'build_freetype -Dharfbuzz=disabled\n' in result:
        raise RuntimeError('Unsafe or repeated stage in resume recipe')
    return result


def inventory(root):
    result = {'files': {}, 'symlinks': {}}
    for p in sorted(root.rglob('*')):
        name = p.relative_to(root).as_posix()
        if p.is_symlink():
            if not p.resolve(strict=True).is_relative_to(root.resolve(strict=True)):
                raise RuntimeError('Target link escapes private prefix: ' + name)
            result['symlinks'][name] = os.readlink(p)
        elif p.is_file():
            result['files'][name] = digest(p)
    return result


def verify_fontconfig(kit, work):
    source = kit / 'sources/20-fontconfig-2.18.3.tar.gz'
    root = work / 'deps/fontconfig'
    checked = 0
    with tarfile.open(source) as t:
        for m in t.getmembers():
            if not m.isfile():
                continue
            rel = PurePosixPath(m.name).parts[1:]
            if not rel or '..' in rel:
                raise RuntimeError('Unexpected Fontconfig source path')
            name = '/'.join(rel)
            expected = t.extractfile(m).read()
            if name == 'meson.build':
                expected = b''.join(line for line in expected.splitlines(keepends=True) if b"subdir('its')" not in line)
            elif name == 'src/fcobjs.c':
                expected = b''.join(line for line in expected.splitlines(keepends=True) if b'using without calling FcInit' not in line)
            actual = root.joinpath(*rel)
            if not actual.resolve(strict=True).is_relative_to(root.resolve(strict=True)) or actual.read_bytes() != expected:
                raise RuntimeError('Fontconfig source differs beyond upstream patches: ' + name)
            checked += 1
    if (root / '_build/meson-private/coredata.dat').exists():
        raise RuntimeError('Fontconfig had a configured build; investigate before recovery')
    if (root / '_build-meson-1.11.0').exists() or (root / '_build-meson-1.11.0').is_symlink():
        raise RuntimeError('Resume Fontconfig directory exists; preserve and stop')
    return checked


def prepare(recovery):
    if sys.platform != 'linux' or platform.machine() != 'x86_64' or os.getuid() != 1000 or sys.version_info[:2] != (3, 12):
        raise RuntimeError('Use existing Ubuntu Python 3.12 as adrian, without sudo')
    recovery = recovery.absolute()
    if recovery.parent != Path('/home/adrian') or not recovery.name.startswith('chromapath-meson-recovery-20261014-') or recovery.is_symlink():
        raise RuntimeError('Use a new owned recovery folder, never system/project folders')
    st = recovery.lstat()
    if st.st_uid != os.getuid() or stat.S_IMODE(st.st_mode) != 0o700:
        raise RuntimeError('Recovery folder must be private and owned')
    lock = json.loads((recovery / 'recovery.lock.json').read_text())
    work, kit, project = [Path(lock[k]) for k in ('work', 'original_kit', 'project')]
    for p in (work, kit, project):
        if p.is_symlink() or not p.resolve(strict=True).is_relative_to(Path('/home/adrian')):
            raise RuntimeError('Unexpected existing checkpoint path')
    for filename in ('venv', 'recipe-resume-from-fontconfig.sh', 'recovery-report.json', 'completed-target-manifest.json'):
        p = recovery / filename
        if p.exists() or p.is_symlink():
            raise RuntimeError('Recovery already exists; no overwrite: ' + filename)
    for filename, key in (('prepare-report.json', 'reviewed_prepare_sha256'),
                          ('native-build-report.json', 'failed_build_report_sha256'),
                          ('native-build.log', 'failed_build_log_sha256')):
        if digest(work / filename) != lock[key]:
            raise RuntimeError('Reviewed checkpoint changed: ' + filename)
    previous = json.loads((work / 'native-build-report.json').read_text())
    if previous['status'] != 'native_build_stopped' or previous['existing_runtime_changed']:
        raise RuntimeError('Unexpected build state')
    if 'Meson version is 1.10.1 but project requires >= 1.11.0' not in (work / 'native-build.log').read_text():
        raise RuntimeError('Different failure: do not apply Meson recovery')
    verify_manifest(kit, json.loads((kit / 'kit-manifest.json').read_text())['files'])
    snapshot = json.loads((project / 'ubuntu-bundle-manifest.json').read_text())
    verify_manifest(project, snapshot['files'])
    old_runtime = project / 'runtime/linux-validation'
    old_artifacts = json.loads((old_runtime / 'linux-build.json').read_text())['artifacts']
    verify_manifest(old_runtime, old_artifacts)
    prepared = json.loads((work / 'prepare-report.json').read_text())
    if digest(work / 'prepared-inputs-manifest.json') != prepared['prepared_inputs_manifest_sha256']:
        raise RuntimeError('Original prepared manifest changed')
    verify_manifest(work, json.loads((work / 'prepared-inputs-manifest.json').read_text())['files'])
    for name in ('harfbuzz', 'pixman', 'cairo', 'fribidi', 'pango', 'rsvg', 'cgif', 'uhdr', 'vips', 'freetype-first-pass'):
        p = work / 'deps' / name
        if p.exists() or p.is_symlink():
            raise RuntimeError('Downstream stage already exists; preserve: ' + name)
    font_count = verify_fontconfig(kit, work)
    target_before = inventory(work / 'target')
    for name in ('lib/libaom.a', 'lib/libfreetype.a', 'lib/libarchive.a'):
        if name not in target_before['files']:
            raise RuntimeError('Expected completed archive missing: ' + name)
    wheel = recovery / lock['meson']['filename']
    wheel_files = validate_wheel(wheel, lock['meson'])
    recipe = (work / 'recipe-draft.sh').read_text()
    if digest(work / 'recipe-draft.sh') != prepared['recipe_draft_sha256']:
        raise RuntimeError('Original draft changed')
    resume = resume_recipe(recipe)
    env = dict(os.environ)
    for key in ('PYTHONPATH', 'PYTHONHOME', 'VIRTUAL_ENV'):
        env.pop(key, None)
    env.update(PYTHONNOUSERSITE='1', PYTHONDONTWRITEBYTECODE='1')
    system_before = subprocess.check_output(['/usr/bin/meson', '--version'], env=env, text=True).strip()
    if system_before != '1.10.1':
        raise RuntimeError('System Meson changed; review before proceeding')
    isolated = recovery / 'venv'
    # A new interpreter environment, NOT a toolchain reinstall; no pip/bootstrap/download.
    venv.EnvBuilder(with_pip=False).create(isolated)
    python = isolated / 'bin/python'
    purelib = Path(subprocess.check_output([str(python), '-B', '-c', 'import sysconfig; print(sysconfig.get_path("purelib"))'], env=env, text=True).strip())
    if not purelib.resolve().is_relative_to(isolated.resolve()):
        raise RuntimeError('Private Python site-packages escaped environment')
    with zipfile.ZipFile(wheel) as z:
        z.extractall(purelib)
    meson = isolated / 'bin/meson'
    script = '#!' + str(python) + '\nimport sys\nfrom mesonbuild.mesonmain import main\nsys.exit(main())\n'
    write_new(meson, script.encode())
    meson.chmod(0o700)
    actual = subprocess.check_output([str(meson), '--version'], env=env, text=True).strip()
    if actual != '1.11.0':
        raise RuntimeError('Private Meson version mismatch')
    version_info = subprocess.check_output([str(python), '-B', '-c', 'import sys; print(sys.version.split()[0])'], env=env, text=True).strip()
    json_new(recovery / 'completed-target-manifest.json', target_before)
    write_new(recovery / 'recipe-resume-from-fontconfig.sh', resume.encode())
    subprocess.run(['/bin/bash', '-n', str(recovery / 'recipe-resume-from-fontconfig.sh')], check=True, env=env)
    if inventory(work / 'target') != target_before:
        raise RuntimeError('Existing compiled target changed during preparation')
    verify_manifest(project, snapshot['files'])
    verify_manifest(old_runtime, old_artifacts)
    system_after = subprocess.check_output(['/usr/bin/meson', '--version'], env=env, text=True).strip()
    if system_after != system_before:
        raise RuntimeError('System Meson changed unexpectedly')
    report = {'status':'meson_isolated_resume_draft_prepared_build_not_resumed',
              'linux_executed':True, 'recovery':str(recovery), 'work':str(work), 'original_kit':str(kit),
              'meson_version':actual, 'meson_executable':str(meson), 'private_python':version_info,
              'system_meson_before':system_before, 'system_meson_after':system_after,
              'wheel_sha256':digest(wheel), 'wheel_files_record_verified':wheel_files,
              'fontconfig_source_files_verified':font_count, 'completed_target_files_preserved':len(target_before['files']),
              'completed_target_symlinks_preserved':len(target_before['symlinks']),
              'target_manifest_sha256':digest(recovery / 'completed-target-manifest.json'),
              'resume_recipe_sha256':digest(recovery / 'recipe-resume-from-fontconfig.sh'),
              'resume_point':'Fontconfig meson setup, separate new _build-meson-1.11.0 directory',
              'freetype_second_pass':'Required upstream step with Harfbuzz enabled, NOT repeating completed first pass',
              'snapshot_files_verified':len(snapshot['files']), 'new_packages_in_existing_venv':0,
              'resume_build_executed':False, 'existing_runtime_changed':False, 'candidate_changed':False,
              'serialization_changed':False, 'oracle_parity_executed':False, 'production_approved':False,
              'next_action':'Review receipt and resume draft; do not run draft directly'}
    json_new(recovery / 'recovery-report.json', report)
    print(json.dumps({'status':report['status'], 'report':str(recovery / 'recovery-report.json')}, indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--recovery', type=Path, required=True)
    args = p.parse_args()
    prepare(args.recovery)
