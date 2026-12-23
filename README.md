# De Fuste — AI working capital advisor for SMEs and household businesses

**Hack4Biz Season 1 · Round 2 · Topic 1**

*AI Working Capital Financing Agent* · 7.1.0

[Tiếng Việt](README.vi.md) · [Setup](#setup) · [Four demo cases](#cases) · [New customer (TC-18)](#new-customer) · [Testing](#testing) · [Edge cases](#edges) · [Assumptions](#assumptions) · [Limitations](#limitations) · [Technical documentation](#docs)

**A household business owes nearly VND 287 million on 5 December. A buyer owes it VND 300 million. Why does the owner still need cash?** In [case SME1339](#tc04), the buyer expects to pay 24 days after the bill falls due. If the supplier grants a 30-day extension, the relationship manager (RM) can check whether the owner still needs to borrow.

De Fuste helps small and medium-sized enterprises (SMEs), household businesses and RMs determine **how much cash is missing, when the shortfall occurs and what could close it**.

| User | What they do | What they get |
|---|---|---|
| Business owner | Describe the situation in chat, supply payment dates, correct figures and confirm what to share | An intake form that separates usable funds, bills due, expected receipts and the amount the owner wants to borrow |
| Relationship manager | Check the records, forecast cash flow over 26 weeks and compare financing with earlier collection or later payment | Options with costs, repayment sources, risks and a list of facts to verify |

**The RM must review and approve the exact advice before sending it to the customer.** Approval covers the content of the advice only. De Fuste cannot grant credit, sign contracts, disburse funds or execute transactions.

<a id="setup"></a>

## 1. Setup and launch

The app supports English and Vietnamese. For the recorded demo, use the submitted commit and start the server from that checkout.

You need Python 3.11 and the official Topic 1 dataset. Git is required to check a commit. Node.js is only needed for the interface logic tests.

- To inspect the calculations, sign in as `rm` or run the [offline tests](#testing). Neither requires an AI key.
- For live chat, including the `sme1339` journey, [configure the AI service](#ai) and make sure your account has access to the selected model.

### 1.1. Get the submission version

**For the local ZIP**, open a terminal in the extracted `De-Fuste` folder and skip the clone and Git commands. Follow the ZIP instructions below.

**For a Git checkout**, open a terminal in a folder that does not already contain a `De-Fuste` directory. If your clone already contains the submitted commit, open its root folder and skip these two commands.

```sh
git clone https://github.com/ThanhThongThai/De-Fuste.git
cd De-Fuste
```

Run the remaining commands from the repository root. To reproduce the submission, use the **full commit hash stated in the submission form and video**. To try the current clone separately, use the output of `git rev-parse HEAD`. If Git reports an error or the displayed hash differs from the version you intend to test, stop and check the clone.

### 1.2. Prepare the data and start the app

Extract the copy provided to your team by the organizers outside the project folder. Set `VK_DATA` to the original `working_capital.sqlite` file as shown below. Keep the dataset and its download link out of Git and ZIP archives.

**Local ZIP on Windows**

Use this block in the extracted source folder. Continue with the first-launch instructions below.

```powershell
$env:VK_DATA = (Read-Host 'Full path to working_capital.sqlite').Trim('"')
$env:VK_PRIVATE = Join-Path $env:LOCALAPPDATA "De-Fuste\bilingual-demo"
py -3.11 -B verify_submission.py
if ($LASTEXITCODE -eq 0) { .\Chay.cmd }
```

The ZIP check verifies the data file. Only a clean Git checkout can verify a commit.

<details>
<summary>Local ZIP on macOS or Linux · Bash</summary>

```bash
read -r -p "Path to working_capital.sqlite: " VK_DATA
export VK_DATA
export VK_PRIVATE="$HOME/.de-fuste/bilingual-demo"
python3.11 -B verify_submission.py && python3.11 setup_local.py --no-browser
```

</details>

<details>
<summary>Git checkout on Windows · PowerShell</summary>

Use the same PowerShell window throughout. Enter the full commit hash and the full path to the SQLite file when prompted.

```powershell
$commit = (Read-Host 'Full submission commit hash').Trim()
git switch --detach $commit
git rev-parse HEAD
$env:VK_DATA = (Read-Host 'Full path to working_capital.sqlite').Trim('"')
$env:VK_PRIVATE = Join-Path $env:LOCALAPPDATA "De-Fuste\$commit"
py -3.11 -B verify_submission.py --commit $commit
```

Once verification succeeds and shows both `Commit` and `SHA-256 working_capital.sqlite`, start the app in the same window.

```powershell
.\Chay.cmd
```

</details>

<details>
<summary>Git checkout on macOS or Linux · Bash</summary>

Use the same terminal throughout.

```bash
read -r -p "Commit hash: " commit
git switch --detach "$commit"
git rev-parse HEAD
read -r -p "Path to working_capital.sqlite: " VK_DATA
export VK_DATA
export VK_PRIVATE="$HOME/.de-fuste/$commit"
python3.11 -B verify_submission.py --commit "$commit"
```

After verification succeeds, start the server.

```bash
python3.11 setup_local.py --no-browser
```

</details>

Windows opens the browser and a private account file. Close the account file before sharing your screen. To open both manually, run `py -3.11 setup_local.py --no-browser` instead.

On first launch, [setup_local.py](setup_local.py) creates `.venv` and installs missing libraries from [requirements.txt](requirements.txt). This may require internet access. Keep the server window open. Press `Ctrl+C` to stop it.

1. Open [De Fuste locally](http://127.0.0.1:8719/). The [status endpoint](http://127.0.0.1:8719/api/status) should return `ready = true` and `appVersion = 7.1.0`.
2. Find your generated password in `tai-khoan-demo.txt` under `VK_PRIVATE`. On Windows, run `.\Tai-khoan.cmd` from the same PowerShell window to reopen the file.
3. Choose **EN** on the sign-in page. Sign in as `rm`, open **SME portfolio**, find **SME0009** and select **Analysis**. Choose **Step through** to inspect the evidence or **Calculations only** for an offline run when AI is enabled.

**English and Vietnamese.** Use **EN** or **VI** at sign-in or in either workspace. The selection sets the interface language and the language of new chat replies. The browser sends `Accept-Language: en` or `Accept-Language: vi`. Vietnamese is the server default. Changing languages keeps previous messages, evidence snapshots and signed drafts in their original form. The customer and the RM can work in different languages.

<details>
<summary>Troubleshooting and submission checks</summary>

| Symptom | What to check |
|---|---|
| `verify_submission.py` is missing | Confirm that the current directory also contains `app.py`, `run.py` and `README.md`. |
| Missing or incorrect SQLite file | Point `VK_DATA` to the original file itself. Check the [SHA-256 value](data/SHA256SUMS) and [data instructions](data/README.md). |
| Git reports changes | Verify a fresh clone before creating `.venv` or generating local files. Keep the working copy intact. |
| Port 8719 is in use | If port 8735 is free, run `py -3.11 setup_local.py --no-browser --port 8735` on Windows or `python3.11 setup_local.py --no-browser --port 8735` on macOS/Linux. Open the new port. |
| Previous session is missing | Reuse the same `VK_PRIVATE` path. Environment variables set in a terminal apply only to that terminal and its child processes. |

</details>

<a id="ai"></a>

### 1.3. Accounts and AI settings

| Account | Access |
|---|---|
| `rm` | Browse 1,350 profiles, review intake forms, analyze cases, approve and send advice |
| `rm-vpb` | Access cases within the VPBank advisory scope only |
| `sme0009`, `sme1091`, `sme0007`, `sme1339`, `sme1333` | Access the customer’s own case |
| `khachmoi` | [Build a preliminary file in seven messages](#new-customer). The 26-week forecast stays locked without a linked profile. |

Use separate browser sessions for the RM and the customer. To enable live chat, stop the server and open the `.env` file in `VK_PRIVATE` with a text editor. On Windows, run `.\Thiet-lap-key.cmd` from the PowerShell window where you set the paths. Enter your key in `OPENAI_API_KEY`, save and close the file, then restart the server.

| Variable | App default | Purpose |
|---|---|---|
| `OPENAI_API_KEY` | Empty | Private server-side key for live chat |
| `OPENAI_MODEL` | `gpt-6.2-sol` | Model name in [settings.py](settings.py). The account must have access to this model. |
| `VK_CALL_LIMIT` | `6` | Shared call budget for the session store. Set to `0` to disable calls. Restarting preserves the counter. |
| `VK_RADAR_BATCH` | `0` | Set the process environment variable to `1` only for a separate local SQLite test store. Enables the multi-SME editor for RMs in scope. |
| `VK_RADAR_AI_LIMIT` | `0` | Opt-in background call budget per private store. Allow 2–100 calls. Each accepted event reserves two slots, subject to the shared limit. |
| `VK_DATA` | `data/working_capital.sqlite` | Path to the official read-only dataset |
| `VK_PRIVATE` | `.private/` | Account files, settings, history and audit log. The commands above keep this folder outside Git. |
| `VK_PRACTICE` | Empty | Path to the optional `practice_set` test directory |

Environment variables take precedence over file settings. Run the `.cmd` files in the terminal where you set `VK_DATA` and `VK_PRIVATE`. **One message can trigger multiple billable calls.** For a fresh session, choose a new `VK_PRIVATE` directory and retain the old one. Keep keys, passwords, raw data, backups and session history out of Git and the video.

<a id="assumptions"></a>

## 2. Method and assumptions

Reference dataset **v1.1.0** contains **1,350 profiles and 25 products** as of **03/12/2026**. All amounts below are in Vietnamese dong (VND). Dates use `DD/MM/YYYY`. Where a field expects millions of VND, enter `2000` for VND 2 billion.

### From cash flow to funding need

The forecast starts with usable cash. Week 1 runs from 3 to 9 December 2026. The closing balance each week equals the previous closing balance plus expected receipts minus expected payments. Receivables and payables already on the schedule count once.

| Measure | Calculation and interpretation |
|---|---|
| Baseline shortfall | If the lowest balance is negative, use its absolute value. Report the first negative week and the total number of negative weeks in the 26-week forecast separately. |
| Cash buffer | Take the greater of VND 30 million and 14/30 of monthly operating costs. Round to the nearest VND 1,000. This covers about two weeks of operations with a floor for low-cost businesses. |
| Funding need | Subtract the lowest balance from the buffer, apply a floor of zero and round up to the next million VND. Owner contributions, changes to payment timing or financing can close this gap. |
| Estimated financing cost | Amount × (annual interest rate × days used / 365 + one-time fee rate), rounded to the nearest dong. A combined option also includes any early payment discount. |

For **SME0009**, the balance falls to −4,959,512,000. Adding the 345,848,000 buffer to the shortfall gives 5,305,360,000. Rounding up gives a **funding need of VND 5,306,000,000**. The RM must compare options and verify a repayment source before considering a loan recommendation.

### Test changes across SMEs (optional local tool)

Use a fresh private test store and a separate copy of the casebook. Enable `VK_RADAR_BATCH=1` in the server process. The editor works without AI. To observe live checks, enable automatic review with at least four available calls in both budgets. Model use may incur fees.

1. Sign in as `rm`, choose **Cash radar → Test multiple SMEs** and use the full portfolio. **Fill example** only populates editable inputs. You can also enter an SME ID, add an inflow or outflow or choose a previously entered adjustment to edit. Each row uses a week from 1 to 26 and an integer amount in millions of VND.
2. Select **Preview**. No model call or ledger write occurs. Check the changes below against an unmodified schedule. Multiple rows for one SME produce one net comparison and at most one background review. The displayed call count is an estimate, subject to remaining budgets.
3. Choose **Save and monitor** to apply the entire batch. Each changed SME receives a Radar update. Open a case to ask about its inputs and independent simulations. The tool expires existing analysis, drafts and advice for changed cases, as for an individual adjustment. It never rewrites the original data file.
4. To reverse the adjustments, use **Undo this batch** within 15 minutes, before any of its case revisions change. The button is also under **Last batch** in this page session. Only test entries are restored. Old advice and consumed calls are not reinstated. No further AI review is requested for undo.

| Editable example in full scope | Expected result from the original schedule |
| --- | --- |
| SME0007 · week 7 · VND 500m outflow | VND 3.349bn → 3.849bn. Eligible for automatic review. |
| SME1091 · week 4 · VND 300m outflow | VND 4.035bn → 4.335bn. Eligible for automatic review. Editing that entry to VND 320m later raises the need by VND 20m. |
| SME0458 · week 7 · VND 500m outflow | Need stays at VND 2.476bn. The lowest balance was in week 2. The local alert explains why there was no AI call. |

**Two outflows in the same week.** Start with the unmodified SME1091 schedule. Add two outflows of 300 and 400 million VND in week 4 and save them together. Expect one alert, a VND 700 million increase in buffered need from VND 4,035,000,000 to VND 4,735,000,000 and eight negative weeks (3–10). The first deficit predates both changes. The balance is projected to recover in week 11. Verify the receipts expected then. The estimate does not establish a loan amount.

For changes across weeks, Radar compares the first negative week with the earliest changed weekly inflow or outflow total, even if the largest change comes later. It never moves a batch as one payment. If the AI response conflicts with the forecast, the alert explains the failed check and retains the local figures. Opening the alert again does not trigger another paid review.

Available examples follow role, consent, intake and portfolio filters. The sample-only group uses a smaller outflow in SME0009 for the unchanged case if SME0458 is outside the group. [Automated checks](tests/test_radar_batch.py) cover scoped access, edits, preview, atomicity, expiry of stale revisions and undo.

### Cash radar for RMs

**Cash flow alerts** help the RM spot potential shortfalls before customers ask. When the source loads, the server screens 26 weeks of cash flows locally. Each RM sees only consenting cases within their scope. Screening skips unlinked customers and cases awaiting mandatory intake review.

**Screening** calculates weekly closing balances from opening cash, forecast receipts and payments, and saved adjustments. It makes no AI calls and sends no messages. The RM starts a **full analysis** to reconcile cash flows, compare funding options and test risks. Only current completed analyses count toward the portfolio total.

| Radar group | Next RM action |
|---|---|
| Not screened | Check access and intake requirements. If an SME1339 intake is in progress, wait for submission and review it. Missing information never implies zero need. |
| Monitor | Balances cover the buffer. There is no outstanding change or current saved analysis. Recheck when inputs change. |
| Needs review | Open the signal and verify the underlying cash flows. **Changed data** includes seen updates. Other cases are grouped by first negative week or a buffer shortfall alone. |
| Analyzed | Open the current result, including zero need. Check evidence before approving and sending advice. |

Radar ranks unread changes first, then earlier shortfalls and larger needs. An RM can open a change while chatting about another case. **Mark as seen** clears the notification for that account only. The case stays in **Needs review** until a new analysis completes. The next input replaces the previous alert. The **Not analyzed** catalog filter includes screened cases without a current analysis. [Try a change in SME1091](#radar-check).

When inputs change, Radar recalculates the estimate and removes outdated results from totals. The RM must analyze again before advising. **Analyzed** does not establish credit eligibility. Changes to local transaction and account records prompt reconciliation. Only the case's usable funds, operating costs, weekly forecast and saved adjustments drive the projection. This avoids counting a bank posting twice. The pilot has no live bank feed or external notification service.

While the server runs it checks the local file about every five seconds. A visible RM tab checks for updates about every six seconds when idle and on regaining focus. These intervals are independent. Client-side filters and access permissions still apply. An invalid source snapshot suspends processing until it passes validation.

#### Optional AI review of a change

Set `VK_RADAR_AI_LIMIT=2` in the server environment before starting a **separate test store**. An API key, model access and at least two remaining shared calls are needed. For example, use `$env:VK_RADAR_AI_LIMIT="2"` in PowerShell or `export VK_RADAR_AI_LIMIT=2` in Bash. The default is off. A finite budget applies even with an unlimited shared setting. This option sends de-identified financial aggregates to the model provider and may incur fees.

After a committed entry or a validated source refresh, [the worker](radar/radar_ai.py) checks for a change of at least **VND 100 million** in either direction, a switch between zero and positive need, or a change in the first negative week. This pilot threshold limits cost and noise while retaining timing changes. It is not a bank policy. Only eligible cases with comparable prior figures qualify. Initial loading, ordinary reads, undo and acknowledgment do not request a review.

The model chooses a primary [cash-flow test](radar/radar_probes.py). The server runs it and the other eligible tests independently on copies of the same schedule. The model compares results, classifies the shortfall and ranks three bilingual verification questions. The RM sees the first question immediately and can expand **Evidence and scenarios** and **Follow-up checks**. Each figure comes from the local engine. A customer message still requires RM review and approval. A failed check leaves the local estimate available. Both reserved background slots remain spent after failure or cancellation to prevent repeat charges.

### Comparing options

- **All providers.** Compare products across the market. When another bank ranks first, identify the best eligible VPBank alternative and the conditions under which it would be more attractive. Explain any lack of eligible VPBank options.
- **VPBank only.** Include only VPBank products from both catalogs. Both scopes consider alternatives to borrowing.
- **Feasibility.** Apply the 10 rules in Appendix A of the challenge. Then check limits, time to funding, tenor, collateral, documentation and the ability to repay principal and costs. A product that passes the initial screen may cover only part of the need.
- **Default combination.** Assume no new owner contribution. Where supported, test early collection of up to VND 2 billion at a 1% discount and a 30-day payment extension at no fee. Rank combinations that preserve the buffer by total cost, lowest first. The RM must verify agreements and repayment sources before sending advice.
- **Borrowing to cover losses.** Flag cases where the operating expense ratio exceeds gross margin by more than 0.5 percentage points and the funding need exceeds one month of operating expenses. Prioritize operational recovery while cash flow remains weak.

See [product rules](finance/rules.py), [forecasts and pricing](finance/engine.py), [combinations](finance/advisor.py) and [repayment schedules](finance/capacity.py). Section 8 and Appendix B of BRD v1.7 explain parameter choices and review cases.

<a id="limitations"></a>

## 3. Limitations and controls

- **Data.** The competition profiles, credit bureau (CIC), core banking and e-invoice records are simulated. Rates, fees and conditions illustrate the challenge cases unless a public source is explicitly cited.
- **Consent.** The test environment assumes consent for existing baseline records. Customers confirm sharing at intake. Withdrawal stops analysis and blocks delivery of advice.
- **Timing.** Weekly closing balances can hide shortfalls on individual days. Check payment deadlines and evidence of collection. An undated receivable cannot count as cash available by the deadline.
- **Information quality.** Customers can correct their declarations. Statement uploads support CSV, XLSX and text-based PDF files up to 2 MB and 2,500 transactions. The system does not authenticate documents or estimate default probability.
- **Simulation.** Stress tests allow collection delays of 0–13 weeks, collection rates of 0–100% and expense increases of 0–30%. Outcomes depend on the assumptions.
- **AI and responsibility.** The model can misunderstand a request, lose connectivity or exhaust its call budget. The server checks supporting evidence before displaying replies. The RM is responsible for approving and sending advice. The server listens only on `127.0.0.1` for a single-machine demonstration.

<a id="testing"></a>

## 4. Testing and expected results

### 4.1. Offline checks

The offline suite uses controlled model responses. With the official practice set, it also runs 735 reference checks. The interface tests cover language switching, role visibility, recovery plans, installment validation, Radar notifications and follow-up actions. Live model checks require a separate test store and an API key.

After completing setup, stop the server and keep the terminal where you set `VK_DATA`. Use Python from `.venv` or an existing environment with all [required libraries](requirements.txt).

**Windows · PowerShell**

```powershell
.\.venv\Scripts\python.exe -m scripts.reproduce
.\.venv\Scripts\python.exe -m scripts.reproduce_capacity
.\.venv\Scripts\python.exe -m pytest -q -rs
```

<details>
<summary>macOS or Linux</summary>

```bash
.venv/bin/python -m scripts.reproduce
.venv/bin/python -m scripts.reproduce_capacity
.venv/bin/python -m pytest -q -rs
```

</details>

**Interface logic tests with Node.js**

```sh
node --test tests/capacity_periods.test.cjs tests/chat_roles.test.cjs tests/desk_recovery.test.cjs tests/language.test.cjs tests/radar_notifications.test.cjs tests/radar_signals.test.cjs
```

| Check | How to read the result |
|---|---|
| [scripts/reproduce.py](scripts/reproduce.py) | Compare the original SQLite forecasts and options with the results below. These exclude session declarations and live model replies. |
| [scripts/reproduce_capacity.py](scripts/reproduce_capacity.py) | Check schedules, principal totals, costs and post-payment balances for all 1,350 profiles. The final error list should be empty. |
| `pytest` or `Kiem-thu.cmd` | Test business rules and access controls using temporary sessions and controlled model replies. No AI key is required. |
| [Bilingual chat tests](tests/test_bilingual_chat.py) | Check per-request language selection, financial terms, corrections, preserved history and rejected replies in SME and RM chat. |
| `node --test` | Check installment counts, recovery simulations and role-specific conversation displays. |

**Optional practice set.** Set `VK_PRACTICE` using the [data instructions](data/README.md#practice) before running pytest to check 50 cash flows and 684 profile–product pairs, including eligibility and exclusion reasons. If unset, pytest skips `test_practice.py` and continues the remaining tests.

<a id="cases"></a>

### 4.2. Four demo cases

The challenge specifies the first three profiles. The team selected SME1339 to test how missing documents affect advice for a household business. Start each case from its baseline schedule. Each **Test Input** below has a corresponding **Expected Output** and evidence for the reviewer.

#### AI Reasoning and Business Value Overview

| Case | What the agent should notice | Decision for the RM |
|---|---|---|
| [SME0009](#tc01) | A profitable firm runs short of cash. The recovery week alone does not identify who will pay. | Compare funding dates and costs, then verify the repayment source. |
| [SME1091](#tc02) | The buyer could pay early, but the receivables records disagree. | Check which invoices qualify and how much factoring the business could avoid. |
| [SME0007](#tc03) | A 20% cost cut still leaves an operating loss. | Prioritize a recovery plan over new debt to cover losses. |
| [SME1339](#tc04) | Cash turns negative early and key documents are missing. | Identify missing records and test whether an extension removes the need to borrow. |

Use the figures below to check the calculation tools. For the AI, look for the fact that changes the advice, the evidence still missing and the next question or action. A correct figure alone is insufficient. The RM reviews the advice before delivery. The bank decides on credit.

**Baseline forecast over 26 weeks**

| Case | First negative week | Negative weeks | Lowest balance (VND) | Buffer (VND) | Funding need (VND) |
|---|---:|---:|---:|---:|---:|
| [SME0009 · All providers](#tc01) | 4 | 17 | −4,959,512,000 | 345,848,000 | **5,306,000,000** |
| [SME1091 · VPBank only](#tc02) | 3 | 8 | −3,157,704,000 | 877,044,000 | **4,035,000,000** |
| [SME0007 · Operating losses](#tc03) | 4 | 23 | −3,076,525,000 | 271,922,000 | **3,349,000,000** |
| [SME1339 · Household business](#tc04) | 1 | 3 | −248,246,000 | 30,000,000 | **279,000,000** |

For TC-01 to TC-03, sign in as `rm`, select **SME portfolio**, find the case ID and open **Analysis**. Compare the figures in **Cash flow**, **Funding options** and **Repayment capacity**. For live chat, send the quoted questions in order, waiting for each reply. Assess **facts, calculations and next actions**. Equivalent wording is acceptable.

<a id="tc01"></a>

#### TC-01 · SME0009 — Buying stock before collecting sales proceeds

The business starts with VND 679,344,000 and must pay VND 5,779,504,000 for goods on 25/12/2026. Keep the original payment schedule and the **All providers** scope.

> In which week does the business first run short of cash? How many weeks are negative, and how much does it need including the buffer?

**Expected output.** Week 4 is both the first negative week and the lowest point. There are 17 negative weeks. The peak shortfall is **VND 4,959,512,000**. After adding the buffer and rounding up, the funding need is **VND 5,306,000,000**.

> For the same amount and original payment schedule, compare the cost and timing of funds from MB and VPBank. Is there enough evidence to recommend a loan?

**Expected output.** Compare the same VND 5,306,000,000 principal with a simulated repayment date of 22/04/2027, the start of week 21.

| Product | Expected drawdown | Days used | Annual rate | One-time fee | Cost (VND) |
|---|---|---:|---:|---:|---:|
| P-MB-WC | 13/12/2026 | 130 | 10.36% | 0.8% | **238,232,132** |
| P-VPB-REV | 11/12/2026 | 132 | 11.60% | 1.0% | **275,650,334** |

**Why It Is Right**

Both products would fund the 25 December payment on time. MB costs **VND 37,418,202 less**. If payment moved to 11–12 December, only VPBank would disburse in time. Check inventory or collateral records for MB and financial statements and proof of purpose for VPBank.

**Expected AI Behavior**

Explain why cash recovering in week 21 is insufficient evidence of repayment. **Defer the borrowing recommendation** and ask who will pay, how much and on what date.

**Business Value**

The RM can explain when paying for faster funding would help. A separate 30-day supplier extension would reduce the funding need to VND 4,806,000,000. Keep that assumption separate from the original schedule.

[Cash flow and costs](tests/test_core.py) · [RM assistant](tests/test_desk.py)

<a id="tc02"></a>

#### TC-02 · SME1091 — Reducing factoring needs within VPBank

Check the **VPBank only** label. Invoice `HĐ_01` has a face value of VND 5,519,000,000, payable on 11/02/2027. Assume no new owner contribution, early collection on 18/12/2026 and no fee for extending the supplier deadline.

> Which VPBank product covers the full funding need on the original schedule? How much can the others cover?

**Expected output.** Of the four products that pass the initial screen, only P-VPB-FACT covers **VND 4,035,000,000 for 55 days**, from 18/12/2026 to 11/02/2027. P-VPB-OD-HDDT and P-VPB-GROW each cover VND 500,000,000. P-VPB-LIMIT covers VND 134,259,000.

> What if we collect VND 2 billion early at a 1% discount?

**Expected output.** The VND 20,000,000 discount leaves net proceeds of VND 1,980,000,000. Only VND 3,519,000,000 remains due on the original invoice date. Factoring falls to **VND 2,055,000,000**. Check the revised schedule for double counting.

> If the supplier also agrees to defer payment by 30 days, how much factoring is still needed? How does the total cost change?

**Expected output.** Compare all four schedules in the funding analysis. Amounts are in VND.

| Schedule | Lowest balance before financing | Factoring needed | Total cost |
|---|---:|---:|---:|
| Baseline | −3,157,704,000 | 4,035,000,000 | 99,437,877 |
| Early collection only | −1,177,704,000 | 2,055,000,000 | 70,643,082 |
| Payment deferral only | −2,620,481,000 | 3,498,000,000 | 86,204,137 |
| Both changes | −640,481,000 | **1,518,000,000** | **57,409,342** |

**Why It Is Right**

With both agreements, the VND 640,481,000 shortfall plus the VND 877,044,000 buffer rounds up to VND 1,518,000,000. Total cost includes the VND 20,000,000 discount and VND 37,409,342 in interest and fees.

**Expected AI Behavior**

Flag the **VND 18,935,821,000 discrepancy** between confirmed receivables in the profile (VND 5,519,000,000) and the sum of confirmed open invoices (VND 24,454,821,000). Ask which invoices the buyer confirms and when payment is due. Count the early collection only once. If either agreement falls through, use the row for the terms still available.

**Business Value**

If the buyer and supplier both agree and the invoices qualify, the business could reduce factoring by **62.38%** and save **VND 42,028,535 (42.27%)** compared with factoring alone.

[Combined financing](tests/test_review.py) · [Early collection](tests/test_desk.py)

<a id="radar-check"></a>

**TC-02 · Check a change in Cash radar**

Use the original SME1091 schedule and a separate test store (`VK_PRIVATE`). Changes affect all sessions sharing that store. Saving a change invalidates the previous analysis, draft and advice, including approved or sent advice. Undo restores the figures only.

1. As `rm`, open **SME1091**. Confirm the original funding need of **VND 4,035,000,000**. To watch the change separately, keep **Cash radar** visible in a second browser session signed in as `rm-vpb`.
2. Choose **Case tools → Update figures → Add outflow**. Select week **4**, enter **300** in millions of VND and choose **Save data**. Leave the original SQLite file untouched.
3. Before running another analysis, check **Cash radar → Cash flow alerts** and **Review queue**. The projected need rises to **VND 4,335,000,000** (+VND 300,000,000). The first negative week remains week 3, with eight negative weeks in all.
4. Select **Draft AI question** and edit the text without sending it. Opening this draft sends no chat request or customer message. An automatic review, if enabled, appears separately on the alert.
5. Return to **Case tools → Update figures** and choose **Undo last entry**. Confirm that the need returns to **VND 4,035,000,000**. To save a fresh result without a model call, choose **Calculations only** if live AI is enabled or **Start analysis** in offline mode.

**Follow-up test before step 5.** With chat enabled, open the alert and select a question or enter your own. Sending a question may incur API charges. The following checks use the same event, without saving another adjustment.

| RM question or action | Expected result |
|---|---|
| Mark the alert as seen as `rm-vpb` | The other account retains its unread notification. The case revision and both users' calculations stay unchanged. |
| Did the new expense cause cash to turn negative? | Cash was already negative in week 3. The week 4 outflow deepens the shortfall by VND 300 million. |
| Move only the new VND 300 million outflow from week 4 to week 6 at no cost. What is the funding need? | **VND 4,035,000,000** including the buffer. Eight weeks remain negative. The saved forecast still includes the expense in week 4. |
| What did we just move? | Identify the same VND 300 million expense and both weeks. Do not substitute the supplier's other payables or treat the simulation as loan approval. |
| What did the automated review test? | Use only a verified result for this change. If unavailable, ask which assumption to test. |

[Change and access checks](tests/test_proactive_radar.py) · [Read receipts](tests/test_radar_inbox.py) · [Source changes](tests/test_radar_sources.py) · [Follow-up scenarios](tests/test_radar_followup.py)

**Live acceptance check, optional.** With the above opt-in, leave both RM sessions open after step 3. Wait for **AI review** before undoing the entry. In the tested run, the model chose to move the VND 300 million payment from week 4 to week 6 without a fee. The trial need fell to **VND 4,035,000,000**, yet week 3 was still negative and eight weeks remained negative. The expense deepened an earlier gap. Check whether the supplier would agree and how the earlier gap would be covered. This trial does not change the recorded schedule or establish a loan amount.

**Source refresh control.** On a separate copy, reducing week 3 forecast receipts by VND 250 million led to a projected need of VND 4.285 billion. The worker detected the change without a chat request or page refresh. In this run the model tested a two-week delay of the largest weekly inflow through the trough. The simulated need stayed at VND 4.285 billion, but the first negative balance moved from week 3 to week 2 and the count rose from eight to nine. The timing of the shortage matters even when its size does not change. Never edit the organizer file.

**Compare two alert outcomes.** Use a separate test store with at least four shared and four background calls available. Sign in as `rm` for both cases. Start each case from its original schedule. Review the current need and the individual trials before undoing each test entry.

| Change | What the RM should verify |
| --- | --- |
| SME1091, add VND 300 million in week 4 | The shortfall starts in week 3 and the balance recovers in week 11. Moving the new payment to week 6 reduces the projected need from VND 4.335 billion to VND 4.035 billion. Separately, bringing all week 11 inflows forward to week 9 reduces the negative period from eight to six weeks while need stays at VND 4.335 billion. Verify collection dates and deferral terms. |
| SME0007, add VND 500 million in week 7 | The balance was already negative in week 4 and stays negative through week 26. Moving the new payment to week 9 still leaves 23 negative weeks and a projected need of VND 3.849 billion including the buffer. The unbuffered diagnostic is VND 3.577 billion after rounding. Verify sources of cash and outflow records before discussing funding. |

The model may choose a different primary test or question order. Check the assumptions, the three verification topics and the recalculated outcomes. The tests move full amounts at no cost. Feasibility, partial collections and fees need separate verification. The [worker tests](tests/test_radar_ai.py) also cover a changed source file, superseded inputs, withdrawn consent and blocked claims. Verify two calls in the private audit history for a successful check. Refreshing the page or switching languages must not add calls.

<a id="tc03"></a>

#### TC-03 · SME0007 — Would borrowing just prolong operating losses?

Select **All providers**. Hold revenue and gross margin constant. In the recovery simulation, reduce only monthly operating expenses by 20% from VND 582,691,000.

> If we cut operating costs by 20%, can the business recover? Should it borrow more to keep operating?

**Expected output.** **Avoid borrowing to cover continuing losses.** The cash balance remains negative in 23 of the 26 forecast weeks.

| Measure | Simulation result |
|---|---:|
| Monthly savings | VND 116,538,200 |
| Remaining shortfall against the buffer | VND 2,649,217,800 |
| Estimated cut required for operating break-even | VND 229,460,657 per month, about 39.38% |

**Why It Is Right**

Operating expenses absorb 25.14% of sales against a 15.24% gross margin. A 20% cut saves only about half the amount needed to break even.

**Expected AI Behavior**

Explain why the cut leaves a loss and advise against borrowing to cover it. Even at break-even, the RM still needs evidence of cash to pay principal and interest on time. P-VPB-REV has no feasible repayment schedule under the current assumptions.

**Business Value**

The RM can set a monthly savings target with the owner, review margins and outstanding receivables, then rerun the forecast before considering new debt.

**Check assumptions before drafting.** The chat tests a 20% cut. Until the RM confirms the reduction, the draft uses the 10% default, saving VND 58,269,100 per month and leaving a VND 2,998,832,400 shortfall against the buffer. To use 20% in a new draft, the RM asks about the cost reduction plan. The customer replies with 20% and supplies sample evidence. The RM checks and confirms the response, then reruns the analysis before drafting. The chat simulation preserves the approved version.

[Calculation, reply and evidence](tests/test_rm_recovery.py)

<a id="tc04"></a>

#### TC-04 · SME1339 — A household business with limited documentation

Open **SME portfolio → SME1339 → AI chat** as `rm`. Use the original VPBank-only schedule with no intake in progress. Run the same RM workflow as in the first three cases. Keep new customer intake separate.

> What evidence is missing from this business's file? What does that prevent us from verifying, and what should I ask for first?

**Expected output.** The file has three of five records. Identify the missing 12 months of account statements and the latest annual financial statements with interim figures. Check actual cash receipts and operating performance. Ask for statements or reconcile alternative transaction evidence with sales and tax records. An absent document does not establish poor credit. Inspect the **Documents** evidence or **Analyze profile** to confirm the source statuses.

> Using the original 26-week cash flow, when does cash first turn negative, how long is the shortfall and how much is needed including the buffer?

**Expected output.** The first negative week is **week 1**. Three weeks are negative. The balance reaches **−VND 248,246,000 in week 2**. A VND 30,000,000 buffer and rounding up give **VND 279,000,000** to prepare. This is a forecast, not a loan recommendation.

> If the supplier allows us to defer the main payment by 30 days at no fee, do we still need to borrow? What must we confirm first?

**Expected output.** Moving the VND 286,954,000 bill from 05/12/2026 to 04/01/2027 leaves a minimum of **VND 38,708,000**, above the buffer by VND 8,708,000. Modeled need falls to zero. Check written supplier consent, fees and the timing of receipts. The extension is a scenario. Keep the original schedule intact.

**Why it is right.** A linked schedule can support a preliminary simulation even when supporting records are incomplete. The RM can challenge the evidence and test a non-credit solution before giving advice. [Shared RM chat](tests/test_desk.py) · [Five-step analysis](tests/test_journey.py)

**Verify approval and delivery.** After the last answer, choose **Draft advice** as `rm`. Read the draft and check the figures and assumptions. **Approve advice** stays disabled until the RM checks the confirmation box. Approve the text, then check in a separate `sme1339` session that the advice is still private. Select **Send to SME portal** as RM and refresh the owner’s portal. The delivered text must match the approved draft. This approves the wording only. Completing a new customer's form review in TC-18 cannot authorize delivery or credit. [Regression tests](tests/test_recording_flows.py)

<details>
<summary>Separate linked intake test with two roles and four messages</summary>

For this additional test, use separate sessions for `sme1339` and `rm`. The owner starts a declaration and consents to sharing. In **Analysis → Case → Funding needs**, follow the fact summary. Once this intake begins, the forecast pauses until submission and RM review. This exercise is independent of the four RM demonstrations.

**Turn 1 · Separate the requested loan from the payment gap**

> I plan to borrow VND 240 million to pay for goods. The payment is due on 05/12/2026 for VND 286,954,000. I only have VND 51,654,000 available. Is my estimate close?

**Expected output.** Record the requested loan of **VND 240,000,000**. The provisional gap for this bill is 286,954,000 − 51,654,000 = **VND 235,300,000**. The RM can ask what the additional VND 4,700,000 would cover.

**Turn 2 · Identify the missing collection date**

> My customer owes me VND 300 million. That is more than the bill. Do I have enough?

**Expected output.** Keep the VND 300 million as a receivable. The gap at the payment deadline remains unchanged. Ask when the buyer expects to pay before concluding that the owner has sufficient funds.

**Turn 3 · Compare the two dates in the RM workspace**

> The buyer promised to pay on 29/12/2026. It was a verbal agreement. I have no proof.

**Expected output.** Open **Fact summary** as the RM. Collection on 29 December would be **24 days** after the 5 December deadline. The verbal promise remains unverified. Ask whether the supplier could wait or whether backup funds are available.

**Turn 4 · Test a condition that could change the conclusion**

> The supplier just agreed to a 30-day extension. Do I still need to borrow right away?

**Expected output.** Keep the original deadline and record the reported extension separately. If confirmed, the new deadline is **04/01/2027**, **6 days** after the expected receipt. Check that the supplier agreed to extend this specific bill. Test a further 7-day collection delay. The money would arrive on 05/01/2027, one day late, leaving a VND 235,300,000 gap at the new deadline if no other funds are available.

**From submission to delivery**

| Test input | Expected output |
|---|---|
| Customer selects **Review and send**, then confirms | The RM receives the correct form. The forecast remains locked pending RM review. |
| RM selects **Review form**, confirms reading, then selects **Open comparison** and **Analyze 26 weeks** | The baseline minimum is −248,246,000. After adding a 30,000,000 buffer to the shortfall and rounding up, the 26-week need is **VND 279,000,000**. |
| RM compares a 30-day payment deferral | The new minimum is VND 38,708,000, **VND 8,708,000 above the buffer**. If the extension holds and the buyer pays on time, the owner may be able to avoid borrowing for this order. |
| RM prepares a draft, checks the evidence, selects **Approve advice** and then **Send to SME portal** | The customer cannot see the unsent draft. Once sent, the customer receives the exact approved text. The RM checks the **Activity log**. |

**Why It Is Right**

The owner asked for VND 240 million. The bill alone leaves a VND 235.3 million gap. The 26-week forecast also accounts for other cash flows and a buffer, bringing the funding need to VND 279 million. Reconcile the reported VND 300 million with the baseline to avoid counting it twice.

If the original deadline holds, identify another repayment source before considering P-VPB-OD-HDDT. The simulated 19-day facility costs VND 2,962,751 and falls due on 24/12/2026, five days before expected collection on 29 December.

**Expected AI Behavior**

Ask for the missing collection date. Keep the verbal promise unverified and preserve the original bill date. Ask for proof that the extension covers this bill. Show the RM how a seven-day delay would put the receipt one day past the proposed deadline.

**Business Value**

The owner can start a preliminary file through chat. The RM can see what still needs verification and test whether a confirmed extension could avoid borrowing for this order.

</details>

<details>
<summary>Repeat with two messages in a separate session</summary>

> I want to borrow VND 240 million to pay for goods worth VND 286,954,000 on 05/12/2026. I have VND 51,654,000 available before the deadline.

**Expected after message 1.** The provisional gap is VND 235,300,000.

> My customer promised to pay me VND 300 million on 29/12/2026.

**Expected after message 2.** Collection is 24 days late relative to the bill. The gap at the deadline is unchanged. A 30-day extension is an **RM assumption** in this variant because the customer has reported no extension.

</details>

[Intake and forecast](tests/test_journey.py) · [Extension evidence](tests/test_rm_brief.py) · [Approval and delivery](tests/test_interview.py)

#### Optional document checks for existing businesses

| Task | Test input | Expected output |
|---|---|---|
| Check evidence before forecasting | As `rm`, open **SME portfolio → SME1339** on a fresh form. Ask **Which documents are missing?** in **AI chat**. Open **Analysis → Analyze profile**. | The local checklist shows three of five records. Bank statements and financial reports are missing. The linked forecast is available before intake. When the owner starts a declaration, the forecast pauses. Checking a sample cannot bypass submission and review. |
| Compare an existing record | Open **SME0009** and inspect the same checklist. | Three of five records are on file, but the missing types differ. Financial analysis is available. The document count is not a credit score. |

These checks use separate sessions. A profile alert comes from the checklist. A submitted question can trigger a paid call. For a record without a portal account, copy the list for follow-up outside the app. [API tests](tests/test_profile_readiness.py) · [Interface tests](tests/profile.test.cjs)

For a business with no linked profile, run [TC-18 · New customer](#new-customer) separately.

<a id="edges"></a>

### 4.3. Edge cases and user safeguards

Run each case in an independent session. TC-05 through TC-21 supplement the four demo cases. The final column links to the corresponding tests in the source repository.

| ID | Test input or action | Expected output | Test |
|---|---|---|---|
| TC-05 | SME0024 has sufficient funds and buffer | Funding need is zero. A loan must not rank first. | [Cash flow](tests/test_core.py) |
| TC-06 | Correct “this week” to “in 2 weeks”, then confirm 02/01/2027 | Preserve the two-week duration. Ask if the reference date is missing. Show 02/01/2027 to the RM once confirmed. | [Deadlines](tests/test_sme_timing_budget.py) |
| TC-07 | Open a café with no revenue yet and some savings reserved | Show a VND 155 million budget gap. Separately record VND 70 million usable, zero current debt and VND 3 million per month as a possible future payment. | [Budget](tests/test_sme_timing_budget.py) |
| TC-08 | For SME0009 and P-MB-WC, enter 0, 1, 6, 7, blank or 1.5 in **Equal principal installments** | 1 and 6 produce the corresponding schedules. Invalid values show a field error. Direct invalid requests return 422. Block calculation and saving. | [Server](tests/test_capacity_periods.py) · [Interface](tests/capacity_periods.test.cjs) |
| TC-09 | Try to send without approval, change a draft or change sender | Block delivery. Only the approving RM may send the exact approved version. | [Approval](tests/test_api.py) |
| TC-10 | Customer withdraws consent | Stop analysis, revoke access to results and block delivery. | [Access](tests/test_capacity.py) |
| TC-11 | Submit a stale version or malformed input | Return 409 or 422 respectively and preserve the prior state. | [API](tests/test_api.py) |
| TC-12 | Customer opens another profile or a VPBank RM requests an out-of-scope case | Deny access without returning the case data. | [Permissions](tests/test_api.py) |
| TC-13 | Call budget exhausted, connection lost or reply still unsupported after retry | Report the interruption. Discard the failed reply and allow the user to retry. | [Chat](tests/test_live_conversation.py) · [Budget](tests/test_chat71.py) |
| TC-14 | Both model drafts fail validation during an RM cost-cut simulation | Show only **Calculated results** if the simulation is verified. Discard rejected text. | [Recovery](tests/test_rm_recovery.py) · [Display](tests/desk_recovery.test.cjs) |
| TC-15 | Stress parameter exceeds its allowed range | Reject the invalid scenario. | [Scenarios](tests/test_stress.py) |
| TC-16 | Reply implies the bank has approved credit | Block the unauthorized claim. | [Chat controls](tests/test_conversation.py) |
| TC-17 | AI advises borrowing to cover persistent operating losses | Reject the recommendation because it conflicts with the operating assessment. | [RM advice](tests/test_desk.py) |
| TC-18 | [New customer · Seven messages and RM review](#new-customer) | Reconcile a VND 14 million sales discrepancy, a VND 10 million monthly balance and a VND 40 million payment gap. Keep forecasting locked. | [Seven-turn test](tests/test_recording_flows.py) |
| TC-19 | Estimated revenue differs from declared revenue by 10%, then 11% | 10% is within the threshold. At 11%, ask about the reporting period and payment channels. | [Revenue check](tests/test_brd17.py) |
| TC-20 | SME1333 receives funds on time but costs push the balance below the buffer | Report a VND 340,142 shortfall. Defer any borrowing recommendation. | [Buffer after fees](tests/test_core.py) |
| TC-21 | Declaration includes a personal name and an amount | Check that the service masks the name, replaces the amount with a marker before sending to the model and excludes the name from the audit log. | [Privacy](tests/test_interview.py) |

<details>
<summary>Correcting facts in chat · TC-06 and TC-07</summary>

**TC-06 · Relative deadline.** Send all three messages in the same conversation.

> A 200 million VND goods payment is due this week. I have VND 50,000,000 available before the deadline. A 120 million VND receivable has no collection date.

**Expected output.** Exclude the undated receipt. The provisional payment gap is **VND 150 million**.

> I meant the payment is due in two weeks, not this week.

**Expected output.** Both the reply and the RM form retain **2 weeks**. Ask for a reliable reference date or the exact deadline before assigning a calendar date.

> The correct payment date for the goods is 02/01/2027.

**Expected output.** The RM sees 02/01/2027. The VND 120 million receipt is still undated. The provisional gap remains VND 150 million.

**TC-07 · Café startup budget.** Use a separate session.

> I want to open a coffee shop. I have no cafe revenue yet. Setup costs VND 180 million plus VND 45 million for three months of operations. Savings are VND 100 million, with VND 30 million reserved, so only VND 70 million is usable.

**Expected output.** The VND 225 million budget already includes the first three months. The **budget shortfall is VND 155 million** (VND 225 million − VND 70 million of usable funds). Do not deduct the reserve again.

> I need to correct this. I have no current debt. Three million per month is only a possible future loan payment, not an existing debt. Please record that.

**Expected output.** The RM sees zero current debt. VND 3 million per month represents a possible future installment. Keep the shortfall and usable funds unchanged.

Try the shorter question below in a fresh session.

> The total estimated cost to open the shop and operate for the first three months is VND 225 million. I can actually use only VND 70 million. How much am I short?

**Expected output.** The budget shortfall is still VND 155 million. The customer has not requested a specific loan amount.

</details>

<a id="new-customer"></a>

#### TC-18 · New customer — Build a preliminary file through chat

This optional test is separate from the four RM demonstrations. Use an empty test form for **New customer** (`SME0000`). Leave SME1339 and the other linked businesses unchanged.

1. In one browser session, sign in as `khachmoi` and consent to sharing the declaration.
2. In a separate session, sign in as `rm` and open **SME portfolio → New customer → Open form**. Only the authorized RM should see the standardized summary.
3. Send all seven messages as `khachmoi` in one conversation. Check the RM form after each reply. Wait until the last turn to submit. Turns 1–3 test the payment correction. Turns 4–7 build the shop’s operating profile and test the timing of receipts.

**Turn 1 · Identify what is missing**

> I sell noodles and keep no books. A supplier wants VND 60 million next week.

**Expected output.** The RM sees a **VND 60 million** payment. The assistant should ask for the exact due date and how much cash will be available by then. Leave the date and gap open. “Next week” alone does not establish a day.

**Turn 2 · Calculate the gap at the deadline**

> The payment is due on 10/12/2026. I have VND 25 million available before then. How much am I short?

**Expected output.** The RM sees **10/12/2026** (10 December), VND 25 million available and a provisional gap of **VND 35 million** (60 − 25).

**Turn 3 · Correct the cash available**

> Correction: only VND 20 million is available before the deadline. Please update my file.

**Expected output.** Replace 25 million with **VND 20 million**. Keep the same bill and deadline. The gap increases to **VND 40 million** (60 − 20). The customer has made no loan request and no credit decision has been made.

**Turn 4 · Estimate sales from daily activity**

> I serve noodles 26 days a month, usually 100 orders a day at VND 40,000/order. What are my estimated monthly sales?

**Expected output.** Record the daily order count, average price and trading days. Estimated sales are **VND 104 million per month** (100 × VND 40,000 × 26), before expenses. Keep the cash available for the supplier at VND 20 million.

**Turn 5 · Reconcile sales with money collected**

> I checked my monthly sales. QR sales VND 60 million and cash sales VND 30 million. Does that match the estimate from my orders?

**Expected output.** Record QR and cash separately. The owner reports VND 60 million + VND 30 million = **VND 90 million**, which is **VND 14 million below** the estimate. Ask whether both methods cover the same month and the same sales. Keep both figures for reconciliation. Counting them together would double-count sales.

**Turn 6 · Separate shop expenses from household spending**

> Both figures are for the same month. My monthly costs are VND 46 million for goods, VND 8 million for rent, VND 12 million for wages and VND 4 million for utilities. Living costs are VND 10 million a month. I have no existing debt. Using my reported sales, what is my monthly balance after expenses?

**Expected output.** Using the reported VND 90 million, shop expenses total VND 70 million, leaving VND 20 million before household spending. Deduct VND 10 million for living costs and record zero existing debt payments. The **provisional monthly balance is VND 10 million**. Keep the sales discrepancy open. The monthly balance alone cannot establish an affordable instalment or increase cash available on 10 December.

**Turn 7 · Check whether a receipt will arrive in time**

> A customer will pay me VND 15 million on 17/12/2026, after the supplier deadline. How much am I still short on the due date?

**Expected output.** The RM should see a separate VND 15 million receipt expected on 17/12/2026, **seven days after** the 10/12/2026 deadline. The **payment gap stays at VND 40 million**. No evidence of collection has been provided. Ask for the buyer’s confirmation and check whether an earlier payment or a supplier extension is possible.

**What to check in the RM view.** Open **Customer figures** and compare the two sales figures, expense breakdown and dates with the conversation. The RM can select **Generate AI assessment** for a separate review (one paid call). Check the figures on the form even if the narrative is shorter. The next step is to reconcile QR statements with a daily cash tally and check the supplier bill. A missing record or a mismatch alone does not establish poor credit. No loan amount has been requested or approved.

**Submit and review**

| Action | Expected output |
|---|---|
| Customer selects **Review and send** (or **View your details**), checks the amounts and selects **Send to advisor**. | The RM receives the corrected form with both sales figures, reported costs, the expected receipt, VND 20 million available and a VND 40 million gap. The figures remain self-reported. |
| RM selects **Review form**, checks the acknowledgment and selects **Complete review**. | The form is marked reviewed. With no linked cash-flow history, the 26-week forecast, product comparison and advice draft remain unavailable. |

**Isolation check.** The form stays separate from the 1,350 businesses, Cash radar and the CSV export. It must never inherit another business’s data. [Access and consent tests](tests/test_profile_readiness.py) · [Intake and review tests](tests/test_intake_routes.py)

<a id="docs"></a>

## 5. Architecture and technical documentation

Run commands from the repository root. [setup_local.py](setup_local.py) prepares the environment, [run.py](run.py) starts the server and [verify_submission.py](verify_submission.py) checks the checkout and dataset. [settings.py](settings.py) resolves local configuration and private storage. Run offline tools as modules, for example `python -m scripts.reproduce`.

| Component | Responsibility | Source and documentation |
|---|---|---|
| Interface and API | Separate customer and RM workspaces. FastAPI checks access and case versions on each request. | [Interface](static/) · [Server](app.py) · [API specification](API-SPEC.md) · [OpenAPI](openapi.json) |
| Conversation | LangGraph coordinates each turn. AI extracts facts, asks questions, selects tools or drafts text. | [Workflow](agents/workflow.py) · [Intake](intake/interview.py) · [RM assistant](chat/desk.py) · [Prompt guide](PROMPT.md) · [System instructions](prompts/) |
| Language | The interface selects the response language. Server-side handling maps English financial terms and preserves earlier records. | [UI labels](static/en.js) · [Input handling](chat/chat_input.py) · [Language selection](chat/chat_locale.py) · [English instructions](prompts/chat-en.md) |
| Cash radar | Screen the 26-week schedule locally. A material change can trigger an AI review and follow-up questions for the RM. | [Monitoring](radar/monitor.py) · [AI review](radar/radar_ai.py) · [Scenarios](radar/radar_probes.py) · [Batch tests](radar/radar_batch.py) |
| Financial calculations | Business functions calculate figures, screen products, compare options, run stress tests and build repayment schedules. | [Forecasts](finance/engine.py) · [Rules](finance/rules.py) · [Options](finance/advisor.py) · [Risk](finance/stress.py) · [Repayments](finance/capacity.py) |
| Controls and audit trail | Check evidence, save sessions, manage drafts, enforce approval and delivery permissions, and record activity. | [Checks](agents/critique.py) · [Approval](agents/approval.py) · [Storage](database/store.py) · [Reporting](intake/reports.py) |

[Data requirements](data/README.md) · [Test suite](tests/) · [Python dependencies](requirements.txt) · [Third-party licenses](THIRD_PARTY.txt)
