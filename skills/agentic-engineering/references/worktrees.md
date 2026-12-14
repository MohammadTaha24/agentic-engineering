# Isolation and delivery

Prefer a single owner for coupled edits. Use separate worktrees only for genuinely independent writes needing isolation and only with authorization. Resolve the project worktree convention, verify the base revision and inspect status including untracked files. Identify uncommitted inputs that a new checkout would miss. Never silently copy secrets or assume a new tree contains the user's changes.

Allocate a distinct path, branch, ports and test resources per writer. Check the baseline first. Worktrees do not isolate shared databases, generated artifacts outside the checkout or external services. Serialize those operations. Name one integration owner. Review changes against the agreed base, integrate one accepted output at a time and rerun affected checks together.

Before delivery inspect the entire diff and new files. Disclose remaining failures. Offer to leave changes local, prepare a commit, open a review or integrate according to the user's workflow. Require specific authorization for Git mutations, publication and cleanup. Verify the actual destination and resulting revision before reporting delivery. Leave dirty or uncertain worktrees intact. Never remove another owner's branch.
