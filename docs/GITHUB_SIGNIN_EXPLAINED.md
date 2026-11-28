# GitHub sign-in, explained

**Date:** 28 Nov 2026 (replaces the token way of 26 Nov 2026) · **What you do:** double-click `github_signin.bat`
once, sign in to GitHub in your browser, click **Authorize**. About 1 minute. No token to make.

---

## 1. What GitHub is for in this project

GitHub keeps a **copy of the app's code on the internet**, in a **private** repository only you can see: a safety copy
away from your PC, and the place to move the project from.

Only the **code and the documents** go to GitHub. Never uploaded (blocked by `.gitignore` and the privacy check):
- the database with your students and tutors (`data/`);
- your Excel workbook and its copies (`excel/`);
- `materials/`;
- the secrets in `.env`;
- the tools (`.tools/`, `.venv/`), including the saved sign-in.

## 2. Why a sign-in is needed at all

GitHub lets nobody put something into a project without signing in, private or public; otherwise strangers could
change your code. So the program that uploads (git) must prove once that it is you. That cannot be skipped. What
*can* be skipped is making a token by hand: the browser sign-in below does it for you.

## 3. How it works here (and why Windows stays unchanged)

- The portable git in `.tools` contains **Git Credential Manager**, GitHub's own sign-in helper. It opens your browser,
  you sign in to GitHub and click **Authorize**, and git gets its key from GitHub.
- Normally that helper saves the key in the Windows password vault (*Credential Manager*), which is outside the project
  folder. **In this project it is set to save the key encrypted in `.tools\gcm-store`** instead: inside the project,
  never uploaded, and readable only by your Windows user.
- Checked on 28 Nov 2026 with a test entry: saved in the project folder, nothing in the Windows vault, nothing in your
  user folder.

## 4. Doing it (about 1 minute)

1. In the project folder, double-click **`github_signin.bat`**.
2. It asks for the repository name: just press **Enter** (`capy-course-manager`).
3. A **Git Credential Manager** window appears: click **Sign in with your browser**.
4. In the browser: sign in to GitHub (if you are not signed in yet) → **Authorize git-ecosystem** (Git Credential
   Manager) → close the browser tab when it says you can.
5. Back in the black window:
   - it says "Signed in as …";
   - it makes the **private** repository `capy-course-manager` (or uses it if it is already there; a *public* one with
     that name is refused);
   - it uploads the project and says **Done**, with the address of your project on GitHub.
6. Press any key to close the window.

From then on `release.bat` uploads every new version by itself.

## 5. What the sign-in allows, and how to take it back

| | |
|---|---|
| Who gets access | Git Credential Manager on this PC, for your GitHub account |
| What it can do | Read and write your repositories (GitHub's standard access for git; it is wider than a one-repository token, but the key never leaves the project folder) |
| Where the key is | `.tools\gcm-store`, encrypted for your Windows user; never uploaded |
| To take it back | GitHub → your picture → **Settings** → **Applications** → **Authorized OAuth Apps** → **Git Credential Manager** → **Revoke**. Then delete the folder `.tools\gcm-store` |
| When you move the project to another PC | Run `github_signin.bat` once on the new PC (the encrypted key only works for your Windows user on this PC) |

## 6. In one sentence

Every upload needs a sign-in; here you give it once in the browser, the key is kept encrypted inside the project
folder (not in Windows), and the private repository is made and filled for you.
