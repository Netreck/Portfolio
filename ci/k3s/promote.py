import os
import re
from pathlib import Path

revision = os.environ["SOURCE_SHA"]
if not re.fullmatch(r"[0-9a-f]{40}", revision):
    raise SystemExit("Invalid source revision")

manifest_directory = os.environ.get("MANIFEST_DIR", "deploy/k3s")
if manifest_directory not in {"deploy/k3s", "deploy/k3s-dev"}:
    raise SystemExit("Invalid manifest directory")
manifests = Path(manifest_directory)
result = {}
for component, filename, containers in (
    ("web", "deployment.yaml", 1),
    ("rag", "rag-deployment.yaml", 2),
):
    selected = os.environ[f"BUILD_{component.upper()}"]
    if selected == "false":
        continue
    if selected != "true":
        raise SystemExit("Invalid component selection")
    digest = os.environ[f"{component.upper()}_DIGEST"]
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
        raise SystemExit(f"Invalid registry digest for {component}")

    manifest = manifests / filename
    content = manifest.read_text()
    updates = (
        (r"(?m)^    platform\.netreck\.io/source-revision: .+$", f'    platform.netreck.io/source-revision: "{revision}"', 1),
        (r"(?m)^          image: .+$", f"          image: portfolio/{component}@{digest}", containers),
    )
    for pattern, replacement, expected in updates:
        content, count = re.subn(pattern, replacement, content)
        if count != expected:
            raise SystemExit(f"{manifest}: expected {expected} matches for {pattern}, found {count}")
    result[manifest] = content

if not result:
    raise SystemExit("No component selected")

for manifest, content in result.items():
    manifest.write_text(content)
