import os
import re
from pathlib import Path

revision = os.environ["SOURCE_SHA"]
if not re.fullmatch(r"[0-9a-f]{40}", revision):
    raise SystemExit("Invalid source revision")

manifests = Path("deploy/k3s")
result = {}
for component, filename, containers in (
    ("web", "deployment.yaml", 1),
    ("rag", "rag-deployment.yaml", 2),
):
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

for manifest, content in result.items():
    manifest.write_text(content)
