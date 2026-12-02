# OneDrive sync: the app updates a file in your shared OneDrive folder by itself (0.17 restart)

**Asked:** 2 Dec 2026 · **Status:** waiting for your answers. Nothing is built or changed yet; the share link has not
been opened.

Your words: "I give you a shareable and editable folder of my OneDrive … then I'll give you an authorization to my
OneDrive account, then every change happened on the selected file inside that folder will be updated automatically for
every processed data inside the webapp." The 0.17 you built uses the OneDrive folder on this PC instead; you did not
intend that.

---

## 1. What I found

- **0.17 today:** Data → Linked Excel file uses the file's path on this PC (`C:\Users\…\OneDrive\…`), and writes only
  when you tap *Update Excel…* after a preview. No file is linked yet and no update has run.
- **Your folder:** given as a OneDrive share link (`1drv.ms/f/…`). To write into it the app needs your permission
  through a **Microsoft sign-in**. A share link alone does not let a program write.
- **Microsoft's way to do this (Microsoft Graph):**
  - **cost:** free with your Microsoft account; no subscription, no card;
  - **sign-in:** you open a Microsoft page, type a short code and tap *Accept*;
  - **what it then allows:** the app may "read and write your OneDrive files". Microsoft cannot limit this to one
    folder, so the app limits itself: it touches only the one file you pick in that folder;
  - **how long it lasts:** the permission keeps working while the app is used at least every 90 days. You can end it
    any time (in the app, or in your Microsoft account settings).
- **Speed, measured on your real data:** one update takes about **6 seconds** (2 s to write the workbook, 3.5 s to
  check it), plus a few seconds to download and upload a 2–4 MB file. Automatic updates are realistic.
- **The file in that folder** (if it is the same "Capy Course Management Excel.xlsx" as on this PC) holds edits the app
  does not have yet:
  - 228 student rows (the app has 217);
  - about 2,800 lesson rows (the app has about 2,740).

  It must be imported once before the first automatic update, or those edits would be written over.
- **Your guideline (chapter 9) says every write to your data shows a preview first** (before → after, Save / Cancel).
  Automatic updates cannot show a preview. This needs your clear OK as an exception (Q3), and I will write it in the
  decision log.
- **Privacy:** your data goes only to your own OneDrive, which counts as your own storage, so it is allowed. The
  sign-in key and the folder link stay on this PC only: never in backups, GitHub or the docs.

## 2. The proposal

1. **Connect once** (Data → OneDrive):
   1. paste the folder link;
   2. tap *Sign in with Microsoft* → a code → microsoft.com/devicelogin → *Accept*;
   3. the app lists the Excel files in that folder → pick one → *Use this file*.
2. **Import it once** (Data → *Import from OneDrive*): the usual import preview and note, so the app has your newest
   edits.
3. **From then on it runs by itself:** after any change saved in the app, it waits about **1 minute** for more changes
   (ten quick changes = one update), then:
   1. downloads the file;
   2. checks that nobody edited it since the app's last update (see Q4);
   3. makes the update on a copy and runs the usual check (CHECK OK, or nothing is written);
   4. uploads it into the same file (same name and link; OneDrive keeps every older version).
4. **What you see:**
   - Data → OneDrive shows *Last update: 14:32 · 3 changes* and the change note;
   - each update is in the Export log ("OneDrive");
   - the copy's WORKFLOW_CHANGE NOTE sheet lists what changed;
   - a red card on Home appears when something needs you: Excel edits to import, the sign-in expired, or no internet;
   - *Undo last update* on the Data page puts the file back as it was.
5. **The PC is off or the app is closed:** the changes wait and go out at the next start. The app still runs only on
   this PC, so nothing serves the internet. The same sign-in would also work if the app goes online one day.
6. **What stays the same:** the downloaded copy on the Data page and `update_excel.bat` (the build check). Practice
   data never goes into the OneDrive file.

## 3. Questions

### First: three things in your file "Capy Course Management Excel.xlsx" (found 2 Dec 2026)

Your newest edits will be imported into the app before the sync starts. Three places need your answer first. Look in
the file in OneDrive; the cells are given exactly.

**QA. Two different children, or one child with a typo?** (sheet CAPYCOURSE SETUP)
- Row 70 and row 96 have the **same nickname** in column P.
- Their **full names in column Q are now different** (cells Q70 and Q96).
- Row 70 is the course with the tutor in T70; row 96 is the course with the tutor in T96.
- On the sheet CAPYCOURSE LESSONS, the tutor of row 70 has their lessons in the area that starts at column **P**
  (student names in column **Q**). There, 49 lessons between rows 211 and 917 still show the full name from **Q96**,
  not the one from Q70.
- **A:** yes, two different children. Q70 is right, and those 49 lessons belong to the child in Q70: the app changes
  them to the Q70 name, in the app and in the Excel.
- **B:** one child. Q70 has a typo: you correct Q70 to the same name as Q96.

**Answer:**A, yes two different children. That's why last time we make the changes from referring the nickname to full name. 

**QB. A new child with the same nickname at the same tutor?** (sheet CAPYCOURSE SETUP)
- Row 230 (new) and row 172 have the **same nickname** in column P and the **same tutor** in column T.
- Their **full names in column Q are different** (cells Q172 and Q230).
- **A:** yes, two children (for example two children both called by the same nickname). The app keeps them as two
  separate courses: I fix the app for this, because today it would treat both rows as one course and move row 172's
  23 lessons to the new child.
- **B:** a mistake. You correct row 230.

**Answer:**A, Yes two different children.

**QC. One lesson with an unknown student** (sheet CAPYCOURSE LESSONS, cell **CW42**: the area that starts at column CV,
row 42). The name there matches no student of that tutor in Setup. Please check it: a typo, or a student not yet in
Setup?

**Answer:**I think there is an error with this, it is [the student], and on the CAPYCOURSE SETUP sheet there are 2 name students with the same full name, it should be the one [the student]. One more thing, please check the excel formula and data validation list, why the name on the CAPYCOURSE LESSONS CW42 cell the name is [the student] (nickname)? There's shouldn't be "(nickname)" on the student name 

### Then: the sync

**Q1. How do you sign in?**
- **A (recommended):** a Microsoft sign-in with a code, using Microsoft's own public app, the same way as in your
  Financial Plan Automation project. Nothing to set up.
- **B:** your own free app registration in Microsoft Entra (about 15 minutes of clicks, step by step). The sign-in
  screen then shows your own app name.

**Answer:**A, yes I mentioned this just like my other project. Last time it worked, this time it shouldn't be any different

**Q2. When should the file be updated?**
- **A (recommended):** automatically, about 1 minute after the last change (changes made close together go out as one
  update).
- **B:** automatically after every single save (more uploads, and more OneDrive versions).
- **C:** automatically at fixed times (for example every hour, or once at night).
- **D:** only when you tap a button (like 0.17 now).

**Answer:**A, proceed with auto update. Make the auto update time customizable within the webapp (for example, every 1 minute, every 5 minutes, or hours, just let me type the type with minutes, hours, days and also update now option)

**Q3. May automatic updates write without a preview?** (an exception to your rule "preview before saving")
- **A (recommended):** yes. Safety instead of a preview:
  - the check must pass, or nothing is written;
  - OneDrive keeps every older version, and the app keeps its own backup;
  - the change note goes into the sheet and the Export log;
  - *Undo last update* on the Data page.
- **B:** no, keep a preview. Then it is not automatic: Home shows "Excel needs an update (5 changes)" and you tap
  Preview → Update.

**Answer:**A, yes no preview needed but safety first. 

**Q4. What if someone edits the Excel itself** (Excel online, the phone, Excel on this PC) and the app does not have
those edits yet?
- **A (recommended):** before each update the app checks whether the file changed since its own last update. If it
  did, automatic updates **pause** and a red card says "The Excel has new edits: import them". You import (with the
  usual preview), and the updates go on.
- **B:** the app writes over those edits (they stay in OneDrive's version history only).
- **C:** the app imports those edits by itself, without a preview (not recommended: an unchecked typo would go
  straight into the app).

**Answer:**A, yes make a feature on the webapp also have a verification feature for the latest updated state of the onedrive excel file. Make it customizable just like question 2, either I can set the update time or select update now.

**Q5. Which file in the folder?**
- **A (recommended):** the app lists the Excel files in the folder and you pick one (you can change it later).
- **B:** always the file named "Capy Course Management Excel.xlsx".

**Answer:**A, just like my other project I can choose the file and change directory within my onedrive directory. But for now let's start with this pre determined folder first 
(the folder link: kept in the app only, not in this file)

**Q6. The 0.17 "file on this PC" feature?**
- **A (recommended):** replace it with the OneDrive sign-in (the path on this PC goes away).
- **B:** keep both ways.

**Answer:**A, yes replace. That's what I mean by restart earlier, because current feature is wrong and not what i expected

**Q7. Importing from that file?**
- **A (recommended):** add *Import from OneDrive* on the Data page: the app downloads the file and shows the usual
  import preview. No downloading and uploading by hand.
- **B:** keep importing by choosing a downloaded file only.

**Answer:**I think this feature won't be necessary because we move the online onedrive excel file instead of uploading from local offline file. Let's see what's your suggestion for this. 

**Q8. Does anything else write into that file?** For example the bot of Financial Plan Automation, or other people
with the edit link. (No recommendation: please tell me.)
- **A:** no, only you (in Excel) and the app.
- **B:** yes: (please say what).

**Answer:**A, no financial plan automation is different project and different work directory as well.

**Q9. The share link:** an *editable* link lets anyone who has it change the folder. After the sign-in the app no
longer needs it to be editable.
- **A (recommended):** after connecting, you change the link to *view only* or remove it (I give you the clicks).
- **B:** keep it as it is.

**Answer:**B, make it editable. I shared it with [a colleague] (other user as well) if you change it to view only she cannot edit it. 
