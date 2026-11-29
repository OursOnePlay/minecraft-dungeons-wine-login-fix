# Minecraft Dungeons: Microsoft login loop on macOS / Wine

Confirmed working by one user on **2026-11-29**, with the Steam edition,
**Bridgeplay 0.7.71 (88), WineCX 11.17 Rosetta, D3DMetal**.
macOS version and Mac model were not recorded. This is a community compatibility
workaround, not an official Microsoft or CodeWeavers fix, and not an authentication bypass.
The Microsoft account and game license remain required.

## Symptoms

After Microsoft sign-in, an embedded page says:

> You have reached a page that is not normally shown.

The game can subsequently report that the profile signed out and return to login.

## What actually worked

The published community workaround changes the first three bytes of Wine's internal
`host_enumerate_credentials` function in `advapi32.dll` to `31 c0 c3`
(`xor eax,eax; ret` on x86-64). This changes host credential enumeration behavior.
We verified that function name from the PE/COFF symbols in the tested DLL.
The exact upstream mechanism was not traced; the claim that macOS Keychain causes
token loss remains the community author's explanation, not a proven root cause here.

**The critical discovery: patch the DLL actually mapped by the game.**
Patching only `pfx/drive_c/windows/system32/advapi32.dll` did not resolve this case.
`lsof` showed that the game loaded a separate, unmodified copy from Bridgeplay's runner:

```text
~/Library/Application Support/bridgeplay/runners/crossover-winecx-11.17/CrossOver/lib/wine/x86_64-windows/advapi32.dll
```

After applying the patch to that runner copy and restarting the game, the user
confirmed that login worked. Persistence across later restarts and other games
was not tested. The runner is shared: changes may affect every game using it.

## Procedure

1. While the game is open, identify its PID and the mapped DLL. Do not publish full
   process arguments, URLs, credentials, account data, or raw logs.

   ```sh
   ps -axo pid=,comm= | grep 'Dungeons-Win64-Shipping.exe'
   lsof -p GAME_PID -Fn | grep -i advapi32
   ```

2. Quit the game and other applications using this runner. Review the shared scope
   before modifying it. Prefer testing a separate runner if your launcher supports that.
3. Inspect the exact DLL (replace the example with the observed path):

   ```sh
   python3 fix.py --dll '/exact/path/from/lsof/advapi32.dll'
   ```

4. Apply the patch:

   ```sh
   python3 fix.py --dll '/exact/path/from/lsof/advapi32.dll' --apply
   ```

5. Restart the game from Steam and complete normal Microsoft sign-in. Success means
   reaching the game with the intended account, not merely closing the login page.

The script defaults to read-only inspection, requires an explicit file path, accepts
only the exact tested original/patched hashes, saves and verifies a backup before
writing, replaces the target atomically, and verifies the result. It rejects
symlink targets and hard-linked files. It does not download code or DLLs, search
for credentials, change the registry, delete caches, or terminate applications.
It does not verify that the game is closed or that this is the mapped DLL;
the operator must do both. It is intended for a local, trusted installation.

## Rollback

Quit applications using the runner, then:

```sh
python3 fix.py --dll '/exact/path/from/lsof/advapi32.dll' --restore
```

The script keeps the verified backup next to the DLL as
`advapi32.dll.before-dungeons-login-fix`. Keep it private and outside Git.
Backups from the original manual investigation used a different suffix;
this script deliberately does not guess which file to restore.

## Exact tested binary

| Property | Value |
| --- | --- |
| Architecture | x86-64 Windows PE |
| Size | 560390 bytes |
| Offset in this exact binary | 138656 (decimal) |
| Original SHA-256 | `69001dcebabd6d4c931bac0e493edf192e7ab73b249f6085b5dab2bd5f2d6b68` |
| Patched SHA-256 | `d9ee4b224986de2f2667796dd0959fd24cac6c60a0a82ee4e4bbe2a85cf2d7a7` |

Do not reuse this offset or signature blindly on another build. Updates may replace
the DLL. Re-check the mapped file and hashes instead of automatically reapplying.
No Microsoft, Wine, or CodeWeavers binaries are redistributed in this repository.

## Other attempts and limits

- Returning to previous pages in the embedded browser did not resolve the loop.
- Renaming `Dungeons/Saved/webcache` to a backup did not resolve it by itself.
- Closing the embedded page did not complete login; the user reported sign-out.
- CEF logs showed GPU initialization errors. They were not proven causal.
- The first prefix-only patch failed; the mapped runner copy remained unpatched.
- The successful trial followed both a cache reset and a runner patch. We did not
  isolate whether the earlier cache reset was a prerequisite.
- A browser-only Microsoft sign-in was not demonstrated to link the game.

## Sources and attribution

The byte patch predates this repository. Our contribution is the Bridgeplay
loaded-DLL diagnosis, case record, and a hash-pinned, reversible script.

- [Original community report and workaround](https://www.reddit.com/r/macgaming/comments/1wwvgwr/fix_finally_solved_minecraft_dungeons_1_infinite/)
- [Community tip hosted by CodeWeavers](https://www.codeweavers.com/compatibility/crossover/tips/minecraft-dungeons/fix-to-minecraft-dungeons-1-infinite-microsoft-sign-in-loop-on-mac)

See [AGENTS.md](AGENTS.md) for instructions to future coding assistants.
