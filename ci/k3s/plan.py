"""Compare each build context with its last promoted commit, even after skipped pushes."""
from pathlib import Path
import os
import re
import subprocess
import sys

INPUTS = {
    "web": ("web", "ci/k3s/Containerfile", "ci/k3s/nginx.conf",
            ":(exclude)web/.impeccable", ":(exclude)web/README.md",
            ":(exclude)web/Dockerfile", ":(exclude)web/nginx.conf"),
    "rag": ("rag/app", "rag/tests", "rag/data/uploads", "requirements.txt",
            "ci/k3s/RAG.Containerfile", "ci/k3s/prepare-index.py"),
}
SHARED = ("ci/k3s/build.sh",)
MANIFESTS = {"web": "deployment.yaml", "rag": "rag-deployment.yaml"}


def changed(base, paths):
    if not re.fullmatch(r"[0-9a-f]{40}", base):
        return True
    if subprocess.run(["git", "cat-file", "-e", base + "^{commit}"], stderr=subprocess.DEVNULL).returncode:
        return True
    result = subprocess.run(["git", "diff", "--quiet", base, "HEAD", "--", *SHARED, *paths])
    if result.returncode not in (0, 1):
        result.check_returncode()
    return result.returncode == 1


def main():
    if sys.argv[1:] == ["--check-current"]:
        # Never overwrite a newer application build, even for mixed pushes.
        stale = any(changed(os.environ["SOURCE_SHA"], paths) for paths in INPUTS.values())
        print("stale=" + str(stale).lower())
        return
    target = os.environ.get("COMPONENT") or "both"
    if target not in ("both", "web", "rag"):
        raise SystemExit("Invalid component")
    directory = Path(os.environ["MANIFEST_DIR"])
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    print(f"sha={sha}")
    for name, paths in INPUTS.items():
        manifest = (directory / MANIFESTS[name]).read_text()
        match = re.search(r'platform\.netreck\.io/source-revision: "([a-f0-9]{40})"', manifest)
        force = os.environ.get("REBUILD") == "true" and target in ("both", name)
        build = force or not match or changed(match[1], paths)
        print(f"{name}={str(build).lower()}")


if __name__ == "__main__":
    main()
