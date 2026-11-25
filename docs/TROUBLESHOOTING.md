# When something breaks

| What you see | What to do |
|---|---|
| http://localhost:5055 doesn't open | Double-click `start.bat` and wait for the black window to say "Running on http://127.0.0.1:5055". Keep that window open. |
| "The form expired" | Go back, refresh the page (F5), and do it again. |
| "Too many wrong passwords" | Wait 15 minutes, then try again. |
| The import says the file is too big (online) | Import on this PC instead, then Data → Download backup, and restore that file online. |
| The online app says "No database is connected yet" | Vercel → the project → Storage → connect the Neon database → Deployments → Redeploy. |
| The online setup page says the setup code is missing | Vercel → the project → Settings → Environment Variables → add SETUP_CODE → Redeploy. |
| The exchange rate at the bottom has an old date | The rate service didn't answer; the app keeps the last rate and tries again the next day. |
