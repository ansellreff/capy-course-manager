# GitHub sign-in, explained

**Date:** 26 Nov 2026 · **You don't have to do anything now.** This is only needed later, when we upload the
finished app to GitHub (you decided: build on the PC first, upload later).

---

## 1. What GitHub is for in this project

GitHub keeps a **copy of the app's code on the internet**. It does two jobs:

1. **A safety copy away from your PC.** If your PC breaks, the code is still there.
2. **Vercel reads it from there.** Every time a new version lands on GitHub, Vercel publishes it by itself. You
   don't upload anything to Vercel by hand.

Only the **code** goes to GitHub. Your students' and tutors' data, the database, your Excel copy and the screenshots
never go there (they are blocked by the `.gitignore` list and the privacy check).

## 2. Why uploading needs a sign-in at all

Anyone can *look* at a public project on GitHub, but **nobody can put something into a project without signing in**,
public or private. Otherwise strangers could change your code. So the program that uploads (git) must prove to
GitHub that it is allowed to: it needs a sign-in.

So: **it is not because the project is private.** Every upload needs a sign-in.

## 3. How your other projects did it (and why you never noticed)

In your other projects, the first time git uploaded something, a **browser window popped up**: "Sign in to GitHub
… Authorize Git Credential Manager". You clicked once, and it worked from then on.

What happened behind the scenes: git received a key from GitHub and **saved it in Windows' password vault**
(called *Credential Manager*). That is like ticking "remember my password" in a browser: Windows keeps it, and git
takes it from there every time.

You can see it yourself: **Windows Start → type "Credential Manager" → Windows Credentials** → an entry like
`git:https://github.com`.

## 4. Why this project does it differently

Your rule 1 says: **nothing in Windows changes, everything stays inside the project folder.** Windows' password
vault is *in Windows*, outside the project folder. So in this project I **switched that vault off** for git (the
portable git in `.tools` is set to use it by default; this project now ignores it).

That leaves one way that keeps everything inside the project: a **token**.

## 5. What a token is

A token is **a spare key you cut yourself on the GitHub website**. Compared with your real GitHub password:

| | Your GitHub password | A token for this project |
|---|---|---|
| Opens | Everything in your GitHub account | **Only the one repository** `capy-course-manager` |
| Can do | Everything (also delete, change settings) | **Only upload and read code** |
| Lasts | Until you change it | **Until the date you choose** (for example 1 year) |
| If someone found it | They control your whole account | They could only change this one project's code; you delete the token and it stops working at once |

Think of it as a **hotel key card for one room** instead of the key to your whole house.

## 6. Where the token is kept

In the file `.tools\git-credentials`, **inside the project folder**:

- it is **never uploaded** (the whole `.tools` folder is on the "never upload" list);
- like any saved password, someone using your PC could open it, so treat the project folder as private (the same
  is true for the Windows vault).
- **Never paste the token into a chat, an e-mail or a document.** You type it only into the black window of
  `github_signin.bat`, where it stays hidden.

## 7. When the time comes: making the token (about 3 minutes)

First the empty project on GitHub:

1. Go to **github.com** and sign in.
2. Top right, click **+** → **New repository**.
3. **Repository name:** `capy-course-manager`.
4. Choose **Private**.
5. Leave everything else empty (no README, no .gitignore, no licence).
6. Click **Create repository**.

Then the token:

1. Top right, click your **profile picture** → **Settings**.
2. In the left menu, all the way at the bottom: **Developer settings**.
3. **Personal access tokens** → **Fine-grained tokens** → **Generate new token**.
4. **Token name:** `Capy Course Manager PC` (only a label for you).
5. **Expiration:** pick **1 year** (or a custom date). GitHub e-mails you before it runs out.
6. **Repository access:** choose **Only select repositories** → pick `capy-course-manager`.
7. **Permissions** → **Repository permissions** → find **Contents** → set it to **Read and write**.
   (GitHub adds "Metadata: Read-only" by itself; that's fine. Leave everything else on "No access".)
8. Click **Generate token** at the bottom.
9. GitHub shows the token **once** (it starts with `github_pat_`). Click the copy icon next to it.

Then give it to the project:

1. In the project folder, double-click **`github_signin.bat`**.
2. It asks three things:
   - your **GitHub user name**;
   - the **repository name** (just press Enter for `capy-course-manager`);
   - the **token**: right-click to paste (nothing shows while pasting, that is on purpose), then Enter.
3. It uploads the project and says **Done**, with the address of your project on GitHub.

From then on `release.bat` uploads new versions by itself.

## 8. Later

| Situation | What to do |
|---|---|
| The token expires (GitHub e-mails you ahead) | Make a new token (part 7, steps 1–9 of "the token"), double-click `github_signin.bat` again |
| You think someone saw the token | GitHub → profile picture → Settings → Developer settings → Fine-grained tokens → the token → **Delete**. It stops working at once. Then make a new one |
| You stop using this project | Delete the token the same way |

## 9. In one sentence

Every upload to GitHub needs a sign-in; your other projects let Windows remember it, this project may not change
Windows, so instead you make a small key that opens only this one project, and it is kept inside the project folder.
