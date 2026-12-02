# Outside services

No passwords here. All accounts belong to the owner; turn on two-step login (2FA) where possible.

| Service | For | Free limits (checked 25 Nov 2026) | Renew / watch |
|---|---|---|---|
| GitHub (private repository) | Off-site copy of the code (later also the source for Vercel) | Free for private repositories | Nothing to renew: the browser sign-in (Git Credential Manager, kept in `.tools\gcm-store`) lasts until revoked (GitHub → Settings → Applications) |
| Vercel (Hobby plan) | Hosting the app online | Free, **non-commercial use only**; function and bandwidth limits of the Hobby plan | Revisit the plan when Capy Course use becomes commercial (owner, 25 Nov 2026) |
| Neon (free plan, through Vercel) | The online database | 1 GB storage per project, 100 compute hours per month, 5 GB transfer | Watch the storage once payment records grow |
| Vercel Blob, private store (milestone 5, if chosen in Q2) | Payment proof photos | 1 GB storage, 10 GB transfer, 10,000 simple + 2,000 advanced operations per month; blocked up to 30 days if exceeded; private stores on every plan (checked 27 Nov 2026) | ~100 MB a month: photos deleted after a few months (Q2); the daily self-check watches it |
| ExchangeRate-API open access | IDR / NTD rate, once a day | Free, no key; asks for a credit link (shown in the footer) | — |
| Microsoft account + OneDrive (Microsoft Graph, 0.17) | The app keeps the Excel file in the owner's shared OneDrive folder up to date (Data → Excel file in OneDrive) | Free with a personal Microsoft account; no subscription or card; the app's few calls (an upload of about 3–4 MB per update) are far below Graph's limits; the file counts toward the owner's OneDrive storage, and every update adds a version to its history | The sign-in renews itself while the app is used; if it is not used for about 90 days, or the owner removes the app (account.microsoft.com → Privacy → Apps and services), the card says "Sign in again". The sign-in uses Microsoft's public "Graph Command Line Tools" app, like Financial Plan Automation |

Sources: vercel.com/docs/limits/fair-use-guidelines, neon.com/faqs/free-plan-limits-and-quotas,
vercel.com/docs/vercel-blob/usage-and-pricing, exchangerate-api.com/docs/free.
