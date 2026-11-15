# Orca worktree setup (Windows)

A Git worktree is another checkout of this repository on its own branch.
Ignored dependencies such as `.venv` and `web/node_modules` must be installed
for that checkout. Orca's setup command prepares them when it creates a worktree.

Enter this in Orca's setup-command field for DeepTutor, running from the new
worktree root:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/setup-worktree.ps1
```

Commit the script to the branch used to create new worktrees before they can
use it. Prerequisites: uv and Node.js 22 or newer (including npm) on PATH.
The first run needs internet access. uv can download Python 3.11 through 3.14
if a compatible interpreter is unavailable.

Setup creates a worktree-local `.venv`, installs `.[dev]` in editable mode,
and runs `npm ci --legacy-peer-deps --include=dev` in `web/`, matching CI.
Rerunning updates the Python installation and reinstalls web dependencies
from the lockfile. Failures stop setup and return a nonzero exit code.

Preview without installing:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/setup-worktree.ps1 -DryRun
```

Start the app after setup:

```powershell
.\.venv\Scripts\deeptutor.exe start
```

Setup does not start servers or copy runtime data. Configure model credentials
through the app's settings. Runtime configuration belongs in
`data/user/settings/*.json`; project-root `.env` files are ignored by the app.
