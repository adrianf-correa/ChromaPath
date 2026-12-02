"""Adapt the HASH-PINNED official recipe operationally, never execute it here."""
import re

COMMIT = "6e5971d333377743163edc3ad9e5d0b897abcbc9"


def adapt(recipe):
    adjustments = []

    def change(old, new, expected=1):
        nonlocal recipe
        if recipe.count(old) != expected:
            raise RuntimeError(f"Upstream recipe context changed: {old!r}")
        recipe = recipe.replace(old, new)
        adjustments.append({"old": old, "new": new, "occurrences": expected})

    change("set -e\n", "set -eo pipefail\n")
    change("/packaging/versions.properties", '${CHROMAPATH_BUILD_ROOT}/packaging/versions.properties', 2)
    for name, path in (("DEPS", "deps"), ("TARGET", "target"), ("PACKAGE", "packaging"), ("ROOT", "recipe-root")):
        original = "/root" if name == "ROOT" else "/" + path
        change(name + "=" + original + "\n", name + '="${CHROMAPATH_BUILD_ROOT}/' + path + '"\n')
    change('export MAKEFLAGS="-j$(nproc)"', 'export MAKEFLAGS="-j1"')
    change('CURL="curl --silent --location --retry 3 --retry-max-time 30"', 'CURL="${ROOT}/fetch"')
    change("  rm -rf ${DEPS}/freetype",
           '  if [ -d "${DEPS}/freetype" ]; then mv "${DEPS}/freetype" "${DEPS}/freetype-first-pass"; fi')
    change("cargo update --workspace",
           'cp "${PACKAGE}/Cargo.lock.aligned" Cargo.lock\n' +
           '"${CHROMAPATH_PYTHON}" "${CHROMAPATH_KIT}/check-effective-lock.py" Cargo.lock')
    change("rm -rf ${TARGET}/lib/{pkgconfig,.libs,*.la,cmake}",
           "# Preserve private build libraries/pkgconfig; no recursive cleanup")
    change("rm -rf lib\n", "mv lib lib-unfiltered\n")
    change("/main/THIRD-PARTY-NOTICES.md", f"/{COMMIT}/THIRD-PARTY-NOTICES.md")
    change('-Wl,-Bsymbolic-functions -Wl,--version-script=',
           '-Wl,-Bsymbolic-functions -Wl,-Map=${CHROMAPATH_BUILD_ROOT}/vips-link.map -Wl,--version-script=')
    # pipefail must not turn successful readelf checks into SIGPIPE failures.
    change('grep -qF NODELETE', 'grep -F NODELETE >/dev/null')
    change('grep -qF "::__cxx11::"', 'grep -F "::__cxx11::" >/dev/null')
    # Meson install's automatic rebuild must not default to all VM cores.
    pattern = r"^(\s*)meson install -C _build (.*)$"
    matches = re.findall(pattern, recipe, re.M)
    if len(matches) < 10:
        raise RuntimeError("Unexpected Meson build recipe")
    recipe = re.sub(pattern, lambda m: m[1] + "meson compile -C _build -j1\n" + m[1] +
                    "meson install -C _build --no-rebuild " + m[2], recipe, flags=re.M)
    adjustments.append({"meson_install_no_rebuild": len(matches), "meson_compile_jobs": 1})
    if "rm -rf" in recipe:
        raise RuntimeError("Unreviewed recursive deletion remains")
    # No root/container installation in the active GNU Linux branch.
    prefix = '''#!/usr/bin/env bash
# DRAFT ONLY. Prepared for review; not an executable build entrypoint.
if [ "${CHROMAPATH_RECIPE_REVIEWED:-}" != "yes" ]; then
  printf '%s\\n' 'STOP: draft recipe must be reviewed; use the future isolated build launcher.' >&2
  exit 2
fi
if [ "$(id -u)" = 0 ]; then exit 2; fi
'''
    return prefix + recipe.removeprefix("#!/usr/bin/env bash\n"), adjustments
