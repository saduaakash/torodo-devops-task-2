
#!/usr/bin/env python3
"""Build a deterministic kathavan-api release artefact."""

import ast
import datetime
import gzip
import hashlib
import json
import os
import shutil
import sys
import tarfile
import tokenize

ROOT = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(ROOT, "dist")
STAGING = os.path.join(ROOT, "build", "staging")

SKIP_DIRS = {
    ".git",
    "dist",
    "build",
    ".repro-tmp",
    "__pycache__",
}

TIDY_EXTENSIONS = {".html", ".css", ".js"}

FIXED_TIMESTAMP = "2026-12-10T00:00:00+05:30"


def read_version():
    with open(os.path.join(ROOT, "VERSION"), encoding="utf-8") as f:
        return f.read().strip()


def syntax_check():
    # Check Python syntax without generating .pyc files.
    for dirpath, dirnames, filenames in os.walk(
        os.path.join(ROOT, "src")
    ):
        dirnames[:] = [
            d for d in dirnames if d not in SKIP_DIRS
        ]

        for name in sorted(filenames):
            if name.endswith(".py"):
                path = os.path.join(dirpath, name)
                with tokenize.open(path) as f:
                    source = f.read()
                compile(source, path, "exec")


def collect_files():
    found = []

    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = sorted(
            d for d in dirnames if d not in SKIP_DIRS
        )

        for name in sorted(filenames):
            rel = os.path.relpath(
                os.path.join(dirpath, name), ROOT
            ).replace(os.sep, "/")

            if name.endswith((".pyc", ".pyo")):
                continue

            if rel == "config/local-overrides.json":
                continue

            found.append(rel)

    return sorted(found)


def stage(files):
    if os.path.exists(STAGING):
        shutil.rmtree(STAGING)

    for rel in files:
        src = os.path.join(ROOT, rel)
        dst = os.path.join(STAGING, rel)

        os.makedirs(os.path.dirname(dst), exist_ok=True)

        if os.path.splitext(rel)[1] in TIDY_EXTENSIONS:
            with open(src, encoding="utf-8") as fin:
                content = "".join(
                    line.rstrip() + "\n" for line in fin
                )

            with open(
                dst, "w", encoding="utf-8", newline="\n"
            ) as fout:
                fout.write(content)
        else:
            shutil.copyfile(src, dst)


def sha256_of(path):
    h = hashlib.sha256()

    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)

    return h.hexdigest()


def write_metadata(version, files):
    info = {
        "name": "kathavan-api",
        "version": version,
        "built_at": FIXED_TIMESTAMP,
    }

    with open(
        os.path.join(STAGING, "BUILD-INFO.json"),
        "w",
        encoding="utf-8",
        newline="\n",
    ) as f:
        json.dump(info, f, indent=2, sort_keys=True)
        f.write("\n")

    manifest_files = {
        rel: sha256_of(os.path.join(STAGING, rel))
        for rel in sorted(files)
    }

    manifest = {"files": manifest_files}

    with open(
        os.path.join(STAGING, "MANIFEST.json"),
        "w",
        encoding="utf-8",
        newline="\n",
    ) as f:
        json.dump(manifest, f, indent=2, sort_keys=True)
        f.write("\n")


def make_tarball(version, files):
    os.makedirs(DIST, exist_ok=True)

    prefix = f"kathavan-api-{version}"
    out = os.path.join(DIST, prefix + ".tar.gz")

    members = sorted(
        list(files) + ["BUILD-INFO.json", "MANIFEST.json"]
    )

    with open(out, "wb") as raw:
        with gzip.GzipFile(
            filename="",
            mode="wb",
            fileobj=raw,
            mtime=0,
            compresslevel=9,
        ) as gz:
            with tarfile.open(
                fileobj=gz,
                mode="w",
                format=tarfile.PAX_FORMAT,
            ) as tar:

                for rel in members:
                    path = os.path.join(STAGING, rel)
                    arcname = f"{prefix}/{rel}"

                    info = tar.gettarinfo(
                        path, arcname=arcname
                    )

                    # Normalize archive metadata.
                    info.uid = 0
                    info.gid = 0
                    info.uname = ""
                    info.gname = ""
                    info.mtime = 0
                    info.mode = 0o644

                    with open(path, "rb") as f:
                        tar.addfile(info, f)

    return out


def main():
    version = read_version()

    syntax_check()
    files = collect_files()
    stage(files)
    write_metadata(version, files)

    out = make_tarball(version, files)

    print(f"built {os.path.relpath(out, ROOT)}")
    print(f"sha256 {sha256_of(out)}")


if __name__ == "__main__":
    main()
