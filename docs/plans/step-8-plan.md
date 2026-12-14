# Step 8 plan: Tidy in the browser

**Goal:** someone who'd never open Terminal can tidy a folder. Install once by pasting one line; after that, click the Tidy app and use buttons in the browser.

## The page (`tidy/web.html`)
1. **Which folder?** Big buttons: Downloads, Desktop, Documents (whichever exist), Practice folder. "A different folder..." takes a pasted path. Setting: put exact duplicates aside (on by default).
2. **Here's the plan.** Files grouped by destination, each with a menu to change its folder or "Leave it where it is". Nothing has moved yet.
3. **Tidy up**, then a result with **Undo**. **Done** stops Tidy.

## The server (`tidy/web.py`, `tidy web`)
Standard library `http.server`. Same plan/run/undo code as the command line.
- Listens on 127.0.0.1 only; random port.
- A secret token (in the page address after `#`, which browsers never send anywhere) must come with every request, so other websites can't send commands.
- Checks the Host header (blocks DNS-rebinding tricks).
- Moves only the files the person saw in the preview; files that arrive later stay put.
- Folder names chosen on the page get the same checks as rules (no `..`, not absolute).
- Stops when Done is pressed, or after 30 idle minutes.

## The app (`install.sh`)
On a Mac, the installer builds `~/Applications/Tidy.app`, which runs `tidy web`. Built locally, so Gatekeeper doesn't block it. Never replaces an existing Tidy.app.

## Done when
Tests cover each page action (plan, corrections, run, undo, late files, bad folder names, practice folder) and the server's token/Host checks. A real browser (Playwright) clicks through pick, plan, change, Tidy up, Undo with no console errors. Every earlier test still passes.
