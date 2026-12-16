"""Offline regression tests. Run with python3 ci/k3s/test_release.py."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parent


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.git("init", "-q")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        self.base = self.change("web/index.html")
        self.env = dict(os.environ, MANIFEST_DIR="deploy/k3s", REBUILD="false", COMPONENT="both")
        self.manifests = self.root / self.env["MANIFEST_DIR"]
        self.manifests.mkdir(parents=True)
        self.web = self.manifests / "deployment.yaml"
        self.rag = self.manifests / "rag-deployment.yaml"
        for file, n in ((self.web, 1), (self.rag, 2)):
            file.write_text(f'    platform.netreck.io/source-revision: "{self.base}"\n' +
                            "          image: original\n" * n)

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, text=True).strip()

    def change(self, path):
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("changed")
        self.git("add", path)
        self.git("commit", "-qm", "edit")
        return self.git("rev-parse", "HEAD")

    def script(self, name, *args, **env):
        return subprocess.check_output([sys.executable, SCRIPTS / name, *args],
                                       cwd=self.root, env=self.env | env, text=True,
                                       stderr=subprocess.PIPE).strip()

    def plan(self, **env):
        return dict(line.split("=") for line in self.script("plan.py", **env).splitlines())

    def test_web_only_preserves_rag(self):
        before = self.rag.read_bytes()
        sha = self.change("web/src/site.css")
        self.assertEqual(self.plan(), dict(sha=sha, web="true", rag="false"))
        self.script("promote.py", SOURCE_SHA=sha, BUILD_WEB="true", BUILD_RAG="false",
                    WEB_DIGEST="sha256:" + "a"*64)
        self.assertEqual(before, self.rag.read_bytes())
        self.assertEqual(self.plan()["web"], "false")

    def test_rag_updates_both_image_references(self):
        sha = self.change("rag/data/uploads/profile.txt")
        self.assertEqual(self.plan(), dict(sha=sha, web="false", rag="true"))
        self.script("promote.py", SOURCE_SHA=sha, BUILD_WEB="false", BUILD_RAG="true",
                    RAG_DIGEST="sha256:" + "a"*64)
        self.assertEqual(self.rag.read_text().count("portfolio/rag@sha256:"), 2)
        self.assertEqual(self.plan()["rag"], "false")

    def test_pending_and_stale(self):
        pending = self.change("requirements.txt")
        self.change("ci/k3s/nginx.conf")
        self.assertEqual(self.plan()["rag"], "true")
        self.assertEqual(self.plan()["web"], "true")
        self.assertEqual(self.script("plan.py", "--check-current", SOURCE_SHA=pending), "stale=true")
        before = self.web.read_bytes()
        with self.assertRaises(subprocess.CalledProcessError):
            self.script("promote.py", SOURCE_SHA=pending, BUILD_WEB="true", BUILD_RAG="true",
                        WEB_DIGEST="sha256:" + "c"*64, RAG_DIGEST="")
        self.assertEqual(before, self.web.read_bytes())

    def test_skip_noise_and_manual_selection(self):
        self.change("README.md")
        self.change("rag/data/vector_db/db.sqlite")
        sha = self.change("web/.impeccable/style.md")
        self.assertEqual(self.plan(), dict(sha=sha, web="false", rag="false"))
        self.assertEqual(self.plan(REBUILD="true", COMPONENT="web"),
                         dict(sha=sha, web="true", rag="false"))
        self.assertEqual(self.script("plan.py", "--check-current", SOURCE_SHA=self.base), "stale=false")
        self.change("ci/k3s/build.sh")
        self.assertEqual((self.plan()["web"], self.plan()["rag"]), ("true", "true"))


if __name__ == "__main__":
    unittest.main()
