# -*- coding: utf-8 -*-
"""将 PyInstaller 构建产物打包为对应平台的 Release 分发包。"""
import os
import platform
import sys
import tarfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "release-assets"
TAG = os.environ.get("GITHUB_REF_NAME") or os.environ.get("RELEASE_TAG") or "v1.0.0"


def zip_dir(src: Path, dst: Path, arcname: str):
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for root, _, files in os.walk(src):
            for f in files:
                p = Path(root) / f
                z.write(p, str(Path(arcname) / p.relative_to(src)))


def tar_gz_dir(src: Path, dst: Path, arcname: str):
    with tarfile.open(dst, "w:gz", compresslevel=6) as t:
        t.add(src, arcname=arcname)


def main():
    OUT.mkdir(exist_ok=True)
    if not (ROOT / "dist").exists():
        raise SystemExit("未找到 dist/，请先运行 python -m PyInstaller build.spec --noconfirm")

    if sys.platform == "win32":
        src = ROOT / "dist" / "python-office-desktop"
        name = f"python-office-desktop-{TAG}-win64.zip"
        zip_dir(src, OUT / name, "python-office-desktop")
    elif sys.platform == "darwin":
        arch = platform.machine()  # arm64 / x86_64
        src = ROOT / "dist" / "python-office-desktop.app"
        name = f"python-office-desktop-{TAG}-macos-{arch}.tar.gz"
        tar_gz_dir(src, OUT / name, "python-office-desktop.app")
    else:
        arch = "x64" if platform.machine() in ("x86_64", "AMD64") else platform.machine()
        src = ROOT / "dist" / "python-office-desktop"
        name = f"python-office-desktop-{TAG}-linux-{arch}.tar.gz"
        tar_gz_dir(src, OUT / name, "python-office-desktop")

    if not src.exists():
        raise SystemExit(f"未找到构建产物: {src}")
    size = (OUT / name).stat().st_size / 1024 / 1024
    print(f"PACKAGED: {OUT / name} ({size:.1f} MB)")


if __name__ == "__main__":
    main()
