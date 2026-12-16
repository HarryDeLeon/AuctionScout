import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest


@pytest.mark.skipif(sys.platform != "win32", reason="The distribution script requires Windows PowerShell")
def test_distribution_contains_app_without_local_data(tmp_path: Path):
    root = Path(__file__).resolve().parents[2]
    script = tmp_path / "package-auctionscout.ps1"
    shutil.copyfile(root / "package-auctionscout.ps1", script)

    required = [
        "README.md",
        "LICENSE.md",
        "docker-compose.yml",
        "run-auctionscout.bat",
        "package-auctionscout.bat",
        "backend/Dockerfile",
        "backend/.dockerignore",
        "backend/pyproject.toml",
        "backend/app/__init__.py",
        "backend/app/adapters/example.py",
        "frontend/Dockerfile",
        "frontend/.dockerignore",
        "frontend/index.html",
        "frontend/package.json",
        "frontend/package-lock.json",
        "frontend/tsconfig.json",
        "frontend/vite.config.ts",
        "frontend/nginx/default.conf",
        "frontend/src/App.tsx",
        "frontend/src/styles.css",
    ]
    excluded = [
        ".env",
        ".vscode/settings.json",
        "auction_scout.db",
        "backend/app/local.db-wal",
        "backend/app/secrets.txt",
        "backend/app/__pycache__/cache.pyc",
        "frontend/src/node_modules/private.js",
        "factory/jobs/private.md",
    ]
    for relative in required + excluded:
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("test", encoding="utf-8")

    subprocess.run(
        ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script)],
        check=True,
        capture_output=True,
        text=True,
    )

    archives = list((tmp_path / "dist").glob("*.zip"))
    assert len(archives) == 1
    with zipfile.ZipFile(archives[0]) as archive:
        names = {info.orig_filename for info in archive.infolist()}
    assert all("\\" not in name for name in names)

    assert set(required + ["package-auctionscout.ps1"]) <= names
    assert not set(excluded) & names
