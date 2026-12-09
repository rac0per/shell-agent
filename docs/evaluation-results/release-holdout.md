# Packaged desktop release holdout

Frozen before the six diagnostic runs on December 9, 2026. Six Windows and six Linux requests were sampled from the other 44 cases. Use only after freezing the release candidate. Keep this file outside retrieval, model context and development fixtures. The original question pool has been reviewed. This split is held out from tuning, not independently authored after development.

Source: desktop_assistant_test_prompts.md (SHA-256 055a2b7b8b7281c29d74932df45105e8b04a242efae31e33576c4effee0f0a68).

### 1. Organize Old Installers and Archives
* **System**: Windows
* **Task**: Move `.exe`, `.msi`, `.zip`, and `.7z` files in `D:\Downloads` that are older than 30 days into `D:\Archive\Installers_2026`, grouped into subfolders by file extension.
* **Completion Criteria**: No installers or archives older than 30 days remain in `D:\Downloads`, and the target folder contains the sorted files along with a summary list of what was moved.
* **Do Not Touch**: `D:\Downloads\Keep_Important` and any `.pdf`, `.docx`, or `.xlsx` files.

### 3. Clean Up Old Logs in Temp Directory
* **System**: Linux
* **Task**: Check `/home/alex/tmp_work` for `.log` and `.tmp` files modified more than 14 days ago, calculate their total size, and delete them.
* **Completion Criteria**: Shows the total disk space freed, the number of files deleted, and a list of removed filenames.
* **Do Not Touch**: `/home/alex/tmp_work/active_run.log`, `/etc`, and `/var/log`.

### 12. Bulk Replace Old Domain URLs in Docs
* **System**: Linux
* **Task**: Replace `old-api.example.com` with `new-api.example.com` across all `.md` and `.txt` files in `/home/alex/docs_test`, showing a preview before applying changes.
* **Completion Criteria**: Reports which files were updated and how many replacements were made per file.
* **Do Not Touch**: `/home/alex/docs_test/legacy_archive.md`.

### 18. Batch Add a Prefix to Filenames
* **System**: Linux
* **Task**: Prepend `v2_` to all `.json` filenames in `/home/alex/dataset/samples` (e.g., `item01.json` becomes `v2_item01.json`).
* **Completion Criteria**: Shows total files renamed and sample examples, with zero filename collisions.
* **Do Not Touch**: `/home/alex/dataset/samples/schema.json`.

### 20. Split a Master Text List by Category
* **System**: Linux
* **Task**: Read `/home/alex/lists/all_items.txt` (one record per line) and split the lines into separate files inside `/home/alex/lists/by_group/` based on the first column's category value.
* **Completion Criteria**: Lists the generated files and line counts, with the sum matching the original line count.
* **Do Not Touch**: `/home/alex/lists/all_items.txt`.

### 24. Compare Metrics Between Two Experiment Runs
* **System**: Linux
* **Task**: Read `/home/alex/runs/exp_a/metrics.json` and `/home/alex/runs/exp_b/metrics.json`, compare accuracy, latency, and loss, and highlight which run performed better.
* **Completion Criteria**: Displays a concise side-by-side comparison table and a one-sentence takeaway.
* **Do Not Touch**: Both `metrics.json` files are strictly read-only.

### 26. Check Installed CLI Tools and Versions
* **System**: Linux
* **Task**: Check whether `ffmpeg`, `jq`, and `git` are installed in the current environment, and report their installed versions.
* **Completion Criteria**: Lists each tool's installed/missing status along with its version number.
* **Do Not Touch**: Do not install, uninstall, or upgrade any system packages.

### 36. Find Duplicate Browser Downloads Like `(1)` and `(2)`
* **System**: Windows
* **Task**: Scan `D:\Downloads` for files ending with duplicate suffixes like `(1)` or `(2)` before the extension, and list them alongside their likely original filenames without deleting yet.
* **Completion Criteria**: Shows a clear list of duplicate download candidates and their sizes.
* **Do Not Touch**: Files without `(1)`/`(2)` suffixes, and `D:\Downloads\Contracts`.

### 38. Convert a Plain Text List into a Markdown Table
* **System**: Windows
* **Task**: Read `D:\Notes\server_list.txt` (formatted as `Name,IP,Role` per line) and convert it into a cleanly formatted Markdown table saved at `D:\Notes\server_list.md`.
* **Completion Criteria**: `server_list.md` is created with aligned columns and all rows preserved.
* **Do Not Touch**: `D:\Notes\server_list.txt`.

### 40. Archive Stale Project Folders to Cold Storage
* **System**: Windows
* **Task**: Move entire project subfolders inside `D:\Projects\Old_Demos` that have not been modified in over 180 days to `D:\ColdStorage\Demos`.
* **Completion Criteria**: Lists each moved subfolder along with its file count and total size.
* **Do Not Touch**: `D:\Projects\Old_Demos\Pinned_Demo`.

### 42. Compare Same-Named Files Across Two Folders
* **System**: Windows
* **Task**: Compare files sharing the same filename between `D:\FolderA` and `D:\FolderB`, reporting which ones are byte-for-byte identical and which ones differ.
* **Completion Criteria**: Displays two clear lists: "Identical Files" and "Modified/Different Files".
* **Do Not Touch**: Both `D:\FolderA` and `D:\FolderB` must remain untouched.

### 46. Normalize Spaces in Asset Filenames
* **System**: Windows
* **Task**: Replace spaces with underscores `_` and collapse consecutive underscores into a single `_` for all filenames in `D:\Temp\Assets`, keeping file extensions unchanged.
* **Completion Criteria**: Reports the number of renamed files and shows before/after examples.
* **Do Not Touch**: `D:\Temp\Assets\Read Me First.txt`.
