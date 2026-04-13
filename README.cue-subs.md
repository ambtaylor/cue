# Optional second worktree (OSS note)

This file is a **short addendum** for anyone who keeps a second checkout of this repo (for example a companion **hub** worktree) on a long-lived branch such as `hub-experiments`.

- **Product overview, architecture, and setup:** use the root [`README.md`](./README.md).
- **Why a second folder?** Git allows only one worktree per branch. A common layout is **`cue-oss`** on `main` and a second clone on another branch so you can open both in the IDE without checkout conflicts.
- **Remote:** if this addendum does not appear on your fork’s default branch, it has not been **committed and pushed** there yet.

```bash
git status
git add README.md README.cue-subs.md
git commit -m "docs: align README with control plane and optional worktree note"
git push origin <your-branch>
```

The hub **is** the control plane: **plans/knowledge/rules** for registered projects live under **`docs/projects/{project}/`** on the hub (`control-plane-paths.md`). Application repos hold **no duplicated hub content**—open hub + app together in a multi-root workspace; optional **vault** / **`.jira/`** only where things must stay beside the app.
