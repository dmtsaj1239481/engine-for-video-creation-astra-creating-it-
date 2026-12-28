"""Publish the exact bundled commit to the original repository. No force pushes."""

from pathlib import Path
import os
from tempfile import TemporaryDirectory
import subprocess
import sys

TARGET = "https://github.com/dmtsaj1239481/engine-for-video-creation-astra-creating-it-.git"


def publish():
    root = Path(__file__).resolve().parents[1]
    bundle = root / "Astra.bundle"
    with TemporaryDirectory(prefix="astra-publish-") as folder:
        checkout = Path(folder) / "studio"
        if bundle.is_file():
            subprocess.run(["git", "clone", "--branch", "main", str(bundle), str(checkout)], check=True)
        elif (root / ".git").exists():
            checkout = root
        else:
            raise SystemExit("Extract the complete release ZIP, including Astra.bundle.")

        def git(*args):
            return subprocess.check_output(["git", *args], cwd=checkout, text=True).strip()

        git("merge-base", "--is-ancestor", "d70b8b5132cc44ed0a9a03b1e0adcd660fbd1862", "HEAD")
        head = git("rev-parse", "HEAD")
        print(f"Publishing commit {head} to main in {TARGET}", flush=True)
        if "--check" in sys.argv:
            print("Check only. Nothing uploaded.")
            return
        opts = []
        if os.environ.get("GITHUB_TOKEN"):
            # Read from process environment only. Do not save the token in a remote or credential store.
            helper = '!f() { if test "$1" = get; then printf "%s\\n" "username=x-access-token" "password=$GITHUB_TOKEN"; fi; }; f'
            opts = [
                "-c",
                "credential.helper=",
                "-c",
                "credential.helper=" + helper,
                "-c",
                "http.followRedirects=false",
            ]
        subprocess.run(["git", *opts, "push", TARGET, "HEAD:refs/heads/main"], cwd=checkout, check=True)
        remote = git(*opts, "ls-remote", TARGET, "refs/heads/main")
        if remote.split()[0] != head:
            raise SystemExit("Remote HEAD changed. Review GitHub before retrying.")
        print("Verified the pushed commit on GitHub.")


if __name__ == "__main__":
    try:
        publish()
    except subprocess.CalledProcessError as exc:
        sys.exit(exc.returncode)
