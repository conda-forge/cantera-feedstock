"""Install the C++ stage or a Python variant from its restored SCons work tree."""

import os
from pathlib import Path
import subprocess

env = os.environ
windows = os.name == "nt"
jobs = max(1, int(env["CPU_COUNT"]) // (2 if windows else 1))
python_package = env["CT_PYTHON_PACKAGE"]
options = [f"python_package={python_package}"]

if windows:
    # Cantera selects MSVC flags only for "cl", while conda sets CC and CXX to "cl.exe".
    options += ["CC=cl", "CXX=cl"]

if python_package == "y":
    options.append(f"python_cmd={Path(env['PYTHON']).as_posix()}")
else:
    # SCons saves these settings in cantera.conf for each Python variant.
    prefix = Path(env["PREFIX"]).as_posix()
    options += [
        f"prefix={prefix}",
        "layout=conda",
        "package_build=y",
        "use_pch=n",
        "env_vars=all",
        "f90_interface=n",
        "googletest=none",
        "system_fmt=y",
        "system_eigen=y",
        "system_sundials=y",
        "system_yamlcpp=y",
        "system_highfive=y",
        "hdf_support=y",
        "debug=n",
        "optimize=y",
    ]
    if windows:
        options += ["blas_lapack_libs=openblas", "renamed_shared_libraries=y"]
    else:
        options += [
            f"extra_inc_dirs={prefix}/include",
            f"extra_lib_dirs={prefix}/lib",
            "renamed_shared_libraries=n",
            "blas_lapack_libs=lapack,blas",
            f"cc_flags={env['CFLAGS']}",
        ]
        if env["target_platform"].startswith("osx-"):
            options.append(f"no_debug_linker_flags=-isysroot {env['CONDA_BUILD_SYSROOT']}")

subprocess.run(["scons", "install", f"-j{jobs}", *options], check=True)

if windows and python_package == "y":
    # The Windows wheel bundles a DLL already provided by libcantera.
    (Path(env["SP_DIR"]) / "cantera" / "cantera_shared.dll").unlink()

if python_package == "y" and env["target_platform"].startswith("osx-"):
    # SCons leaves the plugin's install name relative to the build tree.
    plugin = Path(env["PREFIX"]) / "lib" / f"libcantera_python{env['PY_VER'].replace('.', '_')}.dylib"
    subprocess.run(
        [env.get("INSTALL_NAME_TOOL", "install_name_tool"), "-id", f"@rpath/{plugin.name}", plugin],
        check=True,
    )
