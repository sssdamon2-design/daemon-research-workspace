"""Commit only the notebook in an explicitly enabled, local notebook repository."""
import fcntl
import subprocess


def checkpoint(path):
    root = path.parent
    def git(*args, check=True):
        return subprocess.run(["git", "-C", str(root), *args], check=check, capture_output=True, text=True)
    if git("config", "--local", "--get", "researchlog.autocommit", check=False).stdout.strip() != "true":
        return
    git_dir = git("rev-parse", "--absolute-git-dir").stdout.strip()
    with (root / git_dir / "research-log.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        git("add", "--", path.name)
        diff = git("diff", "--cached", "--quiet", "--", path.name, check=False)
        if diff.returncode == 1:
            git("commit", "--only", "-m", "Update research notebook", "--", path.name)
        else:
            diff.check_returncode()
