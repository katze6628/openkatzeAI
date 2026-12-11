"""Tests for ./start.sh --update, --update --latest, --rollback and --version.

A local "GitHub" (a bare git repository) gets commits and release tags; a copy of OpenKatzeAI is then
updated from it with the real start.sh. Nothing is downloaded and no server is started.
"""
import os
import shutil
import subprocess
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


class Update(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.origin = os.path.join(self.tmp, "origin.git")
        self.work = os.path.join(self.tmp, "work")          # where commits are made ("the maintainer")
        self.app = os.path.join(self.tmp, "app")            # the user's copy
        self.env = dict(os.environ, OPENKATZEAI_REPO=self.origin, OPENKATZEAI_NO_BROWSER="1",
                        OPENKATZEAI_PORT="39999", XDG_STATE_HOME=os.path.join(self.tmp, "state"),
                        XDG_DATA_HOME=os.path.join(self.tmp, "data"),
                        GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
        os.environ.update({k: self.env[k] for k in ("GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL")})
        git(self.tmp, "init", "-q", "--bare", "-b", "main", self.origin)
        os.makedirs(self.work)
        git(self.work, "init", "-q", "-b", "main")
        shutil.copy(os.path.join(REPO, "start.sh"), self.work)
        self.commit("0.9.0", "old")
        git(self.work, "remote", "add", "origin", self.origin)
        git(self.work, "push", "-q", "origin", "main")
        git(self.tmp, "clone", "-q", self.origin, self.app)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def commit(self, version, marker, tag=None):
        with open(os.path.join(self.work, "VERSION"), "w") as f:
            f.write(version + "\n")
        with open(os.path.join(self.work, "marker.txt"), "w") as f:
            f.write(marker + "\n")
        git(self.work, "add", "-A")
        git(self.work, "commit", "-q", "-m", f"Version {version} ({marker})")
        if tag:
            git(self.work, "tag", tag)
        if os.path.isdir(os.path.join(self.work, ".git", "refs", "remotes")):
            git(self.work, "push", "-q", "--tags", "origin", "main")

    def start(self, *args):
        p = subprocess.run(["bash", os.path.join(self.app, "start.sh"), *args], cwd=self.app, env=self.env,
                           capture_output=True, text=True, timeout=60)
        return p.returncode, p.stdout + p.stderr

    def marker(self):
        with open(os.path.join(self.app, "marker.txt")) as f:
            return f.read().strip()

    def test_without_releases_follows_main(self):
        self.commit("0.9.1", "newer")
        code, out = self.start("--update")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.marker(), "newer")
        self.assertIn("no release yet", out)

    def test_goes_to_newest_release_not_newer_development(self):
        self.commit("1.0.0", "release", tag="v1.0.0")
        self.commit("1.1.0-dev", "development")
        code, out = self.start("--update")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.marker(), "release")
        self.assertIn("Updated to version 1.0.0 (v1.0.0)", out)
        code, out = self.start("--version")
        self.assertIn("1.0.0 (v1.0.0)", out)
        # running it again changes nothing
        code, out = self.start("--update")
        self.assertIn("already have the newest version", out)

    def test_picks_highest_version_number(self):
        self.commit("1.0.0", "r1", tag="v1.0.0")
        self.commit("1.10.0", "r10", tag="v1.10.0")
        self.commit("1.9.0-hotfix", "r9")              # not tagged
        self.start("--update")
        self.assertEqual(self.marker(), "r10")         # 1.10 > 1.9 > 1.0 (version order, not text order)

    def test_tags_with_and_without_v(self):
        # A release tagged "1.3.0" (without v) must be found next to "v1.2.0" and be seen as newer.
        self.commit("1.2.0", "r12", tag="v1.2.0")
        self.commit("1.3.0", "r13", tag="1.3.0")
        self.commit("1.4.0-dev", "development")
        code, out = self.start("--update")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.marker(), "r13")
        self.commit("1.10.0", "r110", tag="v1.10.0")       # and 1.10 is still newer than 1.3
        self.start("--update")
        self.assertEqual(self.marker(), "r110")

    def test_rollback_and_back(self):
        self.commit("1.0.0", "release", tag="v1.0.0")
        self.start("--update")
        code, out = self.start("--rollback")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.marker(), "old")
        code, out = self.start("--rollback")
        self.assertEqual(self.marker(), "release")

    def test_rollback_without_update(self):
        code, out = self.start("--rollback")
        self.assertNotEqual(code, 0)
        self.assertIn("no earlier version", out)

    def test_latest_then_stays_on_development(self):
        self.commit("1.0.0", "release", tag="v1.0.0")
        self.commit("1.1.0-dev", "development")
        code, out = self.start("--update", "--latest")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.marker(), "development")
        code, out = self.start("--update")               # never goes back in time by itself
        self.assertEqual(self.marker(), "development")
        self.assertIn("newer than the newest release", out)

    def test_own_changes_are_never_overwritten(self):
        self.commit("1.0.0", "release", tag="v1.0.0")
        with open(os.path.join(self.app, "marker.txt"), "w") as f:
            f.write("mine\n")
        code, out = self.start("--update")
        self.assertNotEqual(code, 0)
        self.assertEqual(self.marker(), "mine")
        self.assertIn("You changed these project files", out)

    def test_plain_folder_becomes_a_git_copy_on_the_release(self):
        self.commit("1.0.0", "release", tag="v1.0.0")
        self.commit("1.1.0-dev", "development")
        shutil.rmtree(os.path.join(self.app, ".git"))          # like a downloaded zip
        code, out = self.start("--update")
        self.assertEqual(code, 0, out)
        self.assertTrue(os.path.isdir(os.path.join(self.app, ".git")))
        self.assertEqual(self.marker(), "release")
        backups = [n for n in os.listdir(os.path.join(self.tmp, "state", "openkatzeai")) if n.startswith("backup-before-update")]
        self.assertEqual(len(backups), 1)

    def test_update_is_listed_in_network_activity(self):
        self.start("--update")
        with open(os.path.join(self.tmp, "state", "openkatzeai", "network.log")) as f:
            self.assertIn("Update check for OpenKatzeAI", f.read())


if __name__ == "__main__":
    unittest.main()
