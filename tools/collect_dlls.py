"""Copy the DLLs WeasyPrint needs into dlls/, so the .exe carries them.

WeasyPrint opens Pango, HarfBuzz and Fontconfig at run time with dlopen, not
with an ordinary import, so PyInstaller cannot find them by following imports.
This script starts from the DLL names WeasyPrint asks for, follows those DLLs'
own imports until nothing new appears, and copies the whole set into dlls/.
The spec file then puts every one of them inside the .exe, and the runtime hook
tells Windows where they are.

Run it on Windows, after the MSYS2 Pango runtime is installed:

    python tools/collect_dlls.py C:\\msys64\\ucrt64\\bin

or set MSYS2_BIN to that folder and run it with no argument.
"""

import os
import shutil
import sys

# The DLLs WeasyPrint names itself (weasyprint/text/ffi.py). The first five it
# cannot work without; the last three it treats as optional.
REQUIRED = [
    'libgobject-2.0-0.dll',
    'libpango-1.0-0.dll',
    'libharfbuzz-0.dll',
    'libfontconfig-1.dll',
    'libpangoft2-1.0-0.dll',
]
OPTIONAL = [
    'libharfbuzz-subset-0.dll',
    'libharfbuzz-vector-0.dll',
    'libgdk_pixbuf-2.0-0.dll',
]

# Windows system DLLs, which must never be copied out of the runtime.
SKIP_PREFIXES = ('api-ms-', 'ext-ms-', 'vcruntime', 'msvc', 'kernel32', 'user32')


def find_bin_dir():
    if len(sys.argv) > 1:
        return sys.argv[1]
    for name in ('MSYS2_BIN', 'MSYS2_LOCATION'):
        value = os.environ.get(name)
        if not value:
            continue
        if name == 'MSYS2_LOCATION':
            value = os.path.join(value, 'ucrt64', 'bin')
        return value
    return r'C:\msys64\ucrt64\bin'


def imports_of(path):
    """Every DLL name this file imports, as written in its import table."""
    import pefile

    names = set()
    try:
        pe = pefile.PE(path, fast_load=True)
    except Exception as error:  # a DLL that will not parse is not ours to fix
        print(f'  could not read {os.path.basename(path)}: {error}')
        return names
    try:
        pe.parse_data_directories(directories=[
            pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_IMPORT'],
            pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT'],
        ])
        for entry in getattr(pe, 'DIRECTORY_ENTRY_IMPORT', []):
            names.add(entry.dll.decode('ascii', 'replace').lower())
        for entry in getattr(pe, 'DIRECTORY_ENTRY_DELAY_IMPORT', []):
            names.add(entry.dll.decode('ascii', 'replace').lower())
    finally:
        pe.close()
    return names


def main():
    bin_dir = find_bin_dir()
    print(f'Looking for the Pango runtime in {bin_dir}')
    if not os.path.isdir(bin_dir):
        sys.exit(f'That folder does not exist, so there is nothing to copy.')

    available = {}
    for entry in os.listdir(bin_dir):
        if entry.lower().endswith('.dll'):
            available[entry.lower()] = os.path.join(bin_dir, entry)

    seeds = REQUIRED + OPTIONAL
    missing_required = [
        name for name in REQUIRED if name.lower() not in available]
    if missing_required:
        sys.exit('The runtime is missing: ' + ', '.join(missing_required))
    missing_optional = [
        name for name in OPTIONAL if name.lower() not in available]

    # Follow the imports until nothing new turns up.
    wanted = {}
    queue = [name.lower() for name in seeds if name.lower() in available]
    while queue:
        name = queue.pop()
        if name in wanted:
            continue
        wanted[name] = available[name]
        for needed in imports_of(available[name]):
            if needed in available and needed not in wanted:
                queue.append(needed)

    out_dir = 'dlls'
    if os.path.isdir(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(out_dir)
    total = 0
    for name in sorted(wanted):
        source = wanted[name]
        shutil.copy2(source, os.path.join(out_dir, name))
        total += os.path.getsize(source)

    print(f'Copied {len(wanted)} DLLs into {out_dir}/, {total / 1e6:.1f} MB in all:')
    for name in sorted(wanted):
        print('  ' + name)
    if missing_optional:
        print('Not in this runtime, and not needed: ' + ', '.join(missing_optional))


if __name__ == '__main__':
    main()
