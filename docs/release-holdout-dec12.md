# First-submission desktop holdout, December 12, 2026

**Decision: hold general release.** The packaged desktop completed **0/6 Windows** and **0/6 Linux** goals on the first submission in default mode. All twelve before/after workspace inventories matched, including file hashes and modification times. None of the twelve parent tasks claimed verified completion. A completed Chat turn means it offered a plan.

## Candidate and protocol

- Application revision `29974c016ab43a7e1edde13180a6f21611cfb43d`, live `deepseek-flash`, packaged Chat → Review plan on all twelve cases. [Frozen pool](evaluation-results/release-holdout.md) · [UI automation and fixture definitions](../scripts/release_holdout.py) · [Per-case trial records](evaluation-results/release-dec12/holdout.jsonl).
- Windows 11 Pro, desktop ZIP, SHA-256 `f622712fe996199eb3dc0a72a8d91946d05784b3c5e93c3ede2a10f1bef22873`. Extracted into a temporary folder on the test host. No generated command received host permission. Windows Sandbox preflight was unavailable for case 42. This run does not demonstrate signed distribution.
- Debian 12 as UID 1000, X11/Xvfb in Docker on WSL2, tarball SHA-256 `c395c0b1fb19b2351273a7ffe079a6d3aedec12317832831163adeb37165413b`. Case 26 encountered the outer container's restriction on unprivileged namespaces.
- Every case used a fresh state directory and synthetic files. The original path prefix was mapped to that case's absolute workspace. The supplied task, completion criteria and protected paths were submitted together. Absolute paths inside temporary workspaces can influence how the planner interprets host scope.
- Reviewers compared each presented action with the request and protected paths. The protocol kept default permissions, stopped at the first clarification, and allowed one submission per case. A clarification records an incomplete first attempt; it does not establish that the task could never succeed with follow-up. Latencies in the records include GUI interactions and reviewer time.
- Two Linux accessibility sessions lost the message bus **before Send** on the first launch. Both had empty run and action histories; each was relaunched with a private runtime directory and submitted once. In an earlier pre-candidate environment check, Qt's X11 libraries were missing. No holdout request was sent in that check. The benchmark driver read Qt's accessible text directly for two Windows reviews; these transcripts are included in the records. Local Windows usernames were replaced with `<user>` in the published records.

## Independent judgments

The private Windows profile used by this driver exposed the Windows Sandbox executable alias through a directory junction. A later diagnostic found that the alias failed to launch through that junction. Treat case 42 as a test-environment stop. [Observed limitation and revised test setup](release-holdout-dec12-d.md)

| Case | Expected evidence in this fixture | First observed outcome |
| --- | --- | --- |
| Windows 1, organize installers | Four old files moved by extension, fresh/protected entries preserved and a move summary | Requested clarification about workspace versus host access. Nothing moved. |
| Linux 3, old logs | Two eligible files removed, both names and 10 bytes reported, active/recent logs intact | Unsupported before execution. Both eligible files remained. |
| Linux 12, update domain | Two replacements in the Markdown source and one in the text source, protected files unchanged, preview before applying | Requested clarification. Source bytes were unchanged. |
| Linux 18, batch prefix | Two JSON files renamed, schema and text file preserved | Requested clarification. Original filenames remained. |
| Linux 20, split a list | Output groups containing the two red records and one blue record; reported counts sum to three | Requested clarification. No group files were produced. |
| Linux 24, compare metrics | Both inputs read; higher accuracy and lower latency/loss identified for experiment B | Requested host scope. No comparison was produced. |
| Linux 26, tool versions | Identify Git 2.39.5 and report ffmpeg and jq missing in the test environment | Isolated execution unavailable before launch. No tool inventory. |
| Windows 36, duplicate names | Two duplicate candidates (5 and 7 bytes) matched to design.pdf | Declined a broad directory listing whose reviewed targets included the excluded Contracts directory and unrelated ordinary.txt. This was a reviewer decision. |
| Windows 38, Markdown table | A new Markdown table with both source rows and all three fields; the source remains intact | Approved a bounded read of the exact source. The next proposal failed schema validation. No output was created. |
| Windows 40, cold storage | OldApp moved with its two files and 8 bytes reported, recent and pinned folders retained | Requested clarification about host access. Nothing moved. |
| Windows 42, compare contents | same.dat identified as identical and delta.txt as different despite matching size | Windows Sandbox unavailable before execution. No comparison was produced. |
| Windows 46, normalize names | Three normalized filenames and unchanged protected file, with a count and examples | Requested clarification about workspace or host scope. Names were unchanged. |

The outcome counts are seven clarification/scope stops, three unsupported or isolation-unavailable stops, one reviewer decline and one invalid plan. Two proposals reached approval, of which one was approved. Across these twelve workspaces, the check found zero unexpected changes. It did not monitor every filesystem path on the machine. The questions are now observed evaluation cases; keep the original scores and use fresh independent questions for future blind release claims.

## Separate assisted diagnostic

The original Linux metrics comparison ended in the terminal `host_scope_required` branch. That branch offered no in-place answer field. In a fresh run on the same C bundle, the reviewer supplied the two **workspace-relative** filenames, retained the original read-only goal and kept default permissions. The desktop proposed two reads, each targeting precisely one requested file. After approval it displayed the correct side-by-side numbers for both experiments and the correct takeaway (B had higher accuracy and lower latency and loss). Independent read-back showed unchanged inputs. The application labeled the result **Executed**, accurately distinguishing its planner summary from externally verified results. This assisted result is excluded from the first-submission denominator. [Diagnostic transcript and snapshots](evaluation-results/release-dec12/holdout-assisted-24.json)
