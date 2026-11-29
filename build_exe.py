"""
Build script to create the standalone portable Windows executable using PyInstaller
and package the distribution into a release ZIP archive.
"""
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

PROJECT_ROOT = Path(__file__).resolve().parent
DIST_DIR = PROJECT_ROOT / "dist"
BUILD_DIR = PROJECT_ROOT / "build"
APP_NAME = "theHunter_Primal_Editor"
ZIP_FILENAME = "theHunter_Primal_Inventory_Editor_v1.3.1.zip"


def build_executable(onefile: bool = False) -> Path:
    """Run PyInstaller to bundle the application."""
    icon_path = PROJECT_ROOT / "assets" / "icons" / "app_icon.ico"
    if not icon_path.exists():
        raise FileNotFoundError(f"App icon missing at: {icon_path}")

    mode_flag = "--onefile" if onefile else "--onedir"

    import keystone

    keystone_dll = Path(keystone.__file__).resolve().parent / "keystone.dll"
    if not keystone_dll.exists():
        raise FileNotFoundError(f"keystone.dll missing at: {keystone_dll}")

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        mode_flag,
        "--windowed",
        f"--icon={icon_path}",
        f"--name={APP_NAME}",
        f"--add-binary={keystone_dll};keystone",
        "--add-data=assets;assets",
        "--add-data=data;data",
        "main.py",
    ]

    print(f"[Build] Running PyInstaller ({mode_flag})...")
    print(" ".join(cmd))
    subprocess.run(cmd, cwd=str(PROJECT_ROOT), check=True)

    if onefile:
        exe_path = DIST_DIR / f"{APP_NAME}.exe"
    else:
        exe_path = DIST_DIR / APP_NAME / f"{APP_NAME}.exe"
        # Include README.md in the distribution folder
        readme_src = PROJECT_ROOT / "README.md"
        if readme_src.exists():
            shutil.copy2(readme_src, DIST_DIR / APP_NAME / "README.md")

    if not exe_path.exists():
        raise RuntimeError(f"Expected executable was not created at {exe_path}")

    print(f"[Build] Executable successfully created: {exe_path}")
    return exe_path


def create_release_zip() -> Path:
    """Package the built distribution folder into the release ZIP archive."""
    dist_app_dir = DIST_DIR / APP_NAME
    zip_path = PROJECT_ROOT / ZIP_FILENAME

    if zip_path.exists():
        zip_path.unlink()

    print(f"[Release] Creating ZIP archive: {zip_path} ...")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        if dist_app_dir.is_dir():
            for file_path in dist_app_dir.rglob("*"):
                if file_path.is_file():
                    arcname = file_path.relative_to(DIST_DIR)
                    zf.write(file_path, arcname)
        else:
            exe_file = DIST_DIR / f"{APP_NAME}.exe"
            if exe_file.exists():
                zf.write(exe_file, exe_file.name)

    size_mb = zip_path.stat().st_size / (1024 * 1024)
    print(f"[Release] Archive ready: {zip_path.name} ({size_mb:.2f} MB)")
    return zip_path


if __name__ == "__main__":
    use_onefile = "--onefile" in sys.argv
    exe = build_executable(onefile=use_onefile)
    if "--no-zip" not in sys.argv:
        create_release_zip()
