# Instructions for future AI assistants

- Read README.md before changing files. This is one confirmed case, not a universal fix.
- Never copy user passwords, account identifiers, tokens, auth URLs, raw process
  arguments, screenshots of accounts, browser databases, or private logs into Git.
- Confirm the installed launcher, runner version, architecture, actual mapped DLL,
  and hash. The prefix DLL and the engine installation DLL can both be the wrong target.
- Use `ps` with `comm`, not full arguments; use `lsof` filtered to `advapi32.dll`.
  Inspect only diagnostic data relevant to the problem.
- Ask for explicit approval before broadening a game-local change to a shared runner.
  Explain which other games may be affected. Follow the host's actual approval policy.
- Quit applications using the runner before applying or restoring. Do not kill unrelated apps.
- Default to `fix.py --dll PATH` (inspection). Do not weaken hash checks to make a
  new build pass. Reverse engineer and review a new build separately.
- Preserve a verified original backup, write atomically, verify the resulting hash,
  and provide rollback. Never patch every Wine installation with a wildcard.
- Do not bypass Microsoft authentication or distribute DLLs. No Microsoft application
  was needed in this successful case; normal in-game Microsoft sign-in was still required.
- The patch's internal function was identified from binary symbols. Its broader
  security and credential-storage behavior was not audited. Do not describe it as risk-free.
- Report verified outcomes accurately. A successful write is not successful login.
  Restart, verify the mapped DLL, then verify the intended account can reach gameplay.
- Attribute the original community patch; do not claim this investigation invented it.
- Run `python3 -m unittest discover -s tests -v` after changes.
