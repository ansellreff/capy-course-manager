"""One-time: connect this project to its private GitHub repository and upload it.

The sign-in is kept in .tools\\git-credentials (inside the project, never uploaded), NOT in the Windows password
vault: the portable git's default helper ("manager") is switched off for this project only."""
import getpass
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GIT = os.path.join(ROOT, ".tools", "git", "cmd", "git.exe")
ENV = {**os.environ, "GIT_CONFIG_GLOBAL": os.path.join(ROOT, ".tools", "gitconfig")}


def git(*args) -> int:
    return subprocess.run([GIT, *args], cwd=ROOT, env=ENV).returncode


def main() -> int:
    print("Connect Capy Course Manager to GitHub\n")
    user = input("1. Your GitHub user name: ").strip()
    repo = input("2. The repository name (just press Enter for capy-course-manager): ").strip() or "capy-course-manager"
    token = getpass.getpass("3. Paste the token (it stays hidden), then press Enter: ").strip()
    if not user or not token:
        print("User name and token are both needed. Nothing was changed.")
        return 1
    cred = os.path.join(ROOT, ".tools", "git-credentials")
    with open(cred, "w", encoding="utf-8", newline="\n") as f:
        f.write(f"https://{user}:{token}@github.com\n")
    git("config", "--local", "--replace-all", "credential.helper", "")          # forget "manager" (Windows vault)
    git("config", "--local", "--add", "credential.helper", f'store --file="{cred.replace(os.sep, "/")}"')
    url = f"https://github.com/{user}/{repo}.git"
    has_origin = subprocess.run([GIT, "remote"], cwd=ROOT, env=ENV, capture_output=True, text=True).stdout.strip()
    git("remote", "set-url" if has_origin else "add", "origin", url)
    print("\nUploading...")
    if git("push", "-u", "origin", "main", "--tags") == 0:
        print(f"\nDone: the project is on GitHub (private): https://github.com/{user}/{repo}")
        return 0
    print("\nThe upload did not work. Check the user name, the repository name and the token, then run this again.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
