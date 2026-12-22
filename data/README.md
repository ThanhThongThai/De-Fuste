# Input data

[Tiếng Việt](README.vi.md) · [Application setup](../README.md#setup)

Use the copy supplied directly to your team by the organizers. Extract it outside the repository. Keep the original data, practice set and download links out of Git and submission archives.

## Required application file

Set `VK_DATA` to the full path of `working_capital.sqlite` in the extracted data folder. The application opens this file read-only.

From the folder containing `app.py`, use Python 3.11 or later. Replace the sample path below with your extraction directory.

```powershell
$dataset = 'D:\Hack4Biz\ai-working-capital-financing'
$env:VK_DATA = Join-Path $dataset 'data\working_capital.sqlite'
python verify_submission.py
```

On macOS or Linux, run `export VK_DATA="/path/to/ai-working-capital-financing/data/working_capital.sqlite"`. Start the application from the same terminal.

The verifier reads the file and checks its [SHA-256 value](SHA256SUMS). If the file is missing or does not match, check the path and recover the original file. Leave the reference checksum unchanged. The application opens the input database read-only. For a new session store, point `VK_PRIVATE` to a separate empty directory before starting the server.

<a id="practice"></a>

## Optional practice set

The organizers provide two CSV files for verification. Keep them in the original `practice_set` directory. Do not copy them into `tests/`, commit them or include them in the submission.

After [setting up the Python environment](../README.md#testing), run these commands in the same PowerShell window.

```powershell
$env:VK_PRACTICE = Join-Path $dataset 'practice_set'
python -m pytest -q tests/test_practice.py
```

On macOS or Linux, run `VK_PRACTICE="/path/to/ai-working-capital-financing/practice_set" python -m pytest -q tests/test_practice.py`.

| File | Checks |
|---|---|
| `practice_t1_cashflow.csv` | Lowest balance, trough week and first negative week for 50 profiles |
| `practice_t1_eligibility.csv` | Eligibility result and reasons for 684 profile–product pairs |

If the variable is unset, `python -m pytest -q -rs` skips the practice module. Once it is set, an incorrect path, missing file or incomplete reference set causes a test failure. Restore the default by running `$env:VK_PRACTICE = ''` in PowerShell or `unset VK_PRACTICE` on macOS/Linux.

Share only code, documentation and verification checksums. Keep the original data, keys, accounts, history, logs and backups private to each environment.
