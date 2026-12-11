# Tidy: problem statement

## The problem

Folders like Downloads fill up with loose files faster than anyone cleans them. My own Downloads reached about 145 loose files: lecture PDFs, more than 10 versions of my resume, duplicate downloads, and about 1 GB of old installers. I organized it by hand once, and it filled up again within a few weeks.

The cost is not storage. It's time and stress: finding one file means scrolling through everything, and cleaning up feels risky because you might throw away something you still need. So the mess keeps growing.

## Who it's for

Students, professionals, and anyone whose files end up scattered and hard to navigate. They download a lot, they're comfortable running one command in Terminal, and they want organizing to be fast and safe enough to do every week.

## v1 scope

**In:**
- A rules file (YAML) that says which files go where, matched by name pattern or extension. First match wins.
- `tidy plan <folder>`: a dry-run preview, grouped by destination. Changes nothing.
- `tidy run <folder>`: performs the moves. Never overwrites an existing file; it skips it and reports it.
- A move log (JSON) for every run, and `tidy undo` to reverse the last run.
- Duplicate detection by file contents (hash). Extra copies are flagged and moved to `_to_delete/duplicates/` for review; the original stays.
- Files no rule matches go to `Misc/`.
- Example rules built in, so anyone can start without writing rules from scratch.

**Out (later):**
- Watch mode that files new downloads automatically
- Scheduled runs
- Stats about what was organized
- A simple GUI

**Never:** Tidy never deletes a file. "Cleanup" always means moving files somewhere the user can review.

## How we'll know it works

- **No more scrolling:** after a weekly run, the folder has about 20 loose files or fewer.
- **Nothing lost:** every run leaves the same number of files as before, just in new places. Nothing is ever deleted or overwritten.
- **Undo always works:** `tidy undo` puts every file back where it was, every time. Tests check this on a generated fake folder.
- **Easy to start:** a new user goes from download to first preview in under 2 minutes.
