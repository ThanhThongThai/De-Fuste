# De Fuste · API specification

**Working capital advisory MVP 7.1.0** · [Tiếng Việt](API-SPEC.vi.md) · [Setup](README.md) · [OpenAPI](openapi.json)

| Version | Date | Author | Change |
|---|---|---|---|
| Cash radar | 22 Dec 2026 | De Fuste | RM screening, change alerts and adjustment units |
| English edition | 22 Dec 2026 | De Fuste | Request language and bilingual chat behavior |
| 1.1 | 21 Dec 2026 | De Fuste | Clarified chat access, assumption transfer and intake submission in v6 |
| 1.0 | 20 Dec 2026 | De Fuste | First edition checked against `app.py` and `openapi.json` for MVP 7.1.0 |

## Contents

1. [Sign in](#sign-in)
2. [Open a case](#open)
3. [Give or withdraw consent](#consent)
4. [Conversational intake](#intake)
5. [Preview a statement](#statement)
6. [Run step-by-step analysis](#analysis)
7. [Test a scenario](#scenario)
8. [Check daily repayment capacity](#capacity)
9. [Ask the RM assistant](#desk)
10. [Draft advice](#draft)
11. [Approve and send advice](#decision)
12. [Other endpoints](#other)
13. [Conventions](#conventions)
14. [Status codes](#codes)

[openapi.json](openapi.json) lists 37 paths including the web root and 36 API paths. Examples use MVP responses from synthetic cases. Long arrays are shortened. Descriptive strings are translated for readability. The [original examples](API-SPEC.vi.md) retain the source wording. Case names, identifiers, enums and machine-readable values stay unchanged.

Use `Accept-Language: en` or `Accept-Language: vi` to select the language of new chat replies. Vietnamese is the default. Existing messages, approved advice and evidence snapshots stay in their original form. Some stored labels and error strings may remain in Vietnamese.

## Methods

<a id="sign-in"></a>

### 1. Sign in

Sign in with a demo account and receive a session cookie.

**Request**

| Method | URL |
|---|---|
| POST | `/api/login` |

| Location | Parameter | Type | Required | Description |
|---|---|---|---|---|
| Header | `X-Von-Kip` | string | Yes | Always `1`. |
| Body | `login` | string (1–30) | Yes | Account name, e.g. `rm`, `rm-vpb`, `sme1339` or `khachmoi`. |
| Body | `secret` | string (1–128) | Yes | Machine-specific password. See `Tai-khoan.cmd`. |

**Response**

| Status | Response |
|---|---|
| 200 | User information. Sets the `vk` cookie (HttpOnly, SameSite=Strict, 8 hours). |
| 401 | Invalid credentials. |
| 422 | Missing or unknown field. |
| 429 | More than 18 login attempts per minute from the same machine. |

**Example 200**

```json
{
  "login": "rm",
  "role": "rm",
  "active": "SME1091",
  "usage": { "calls": 0, "tokensIn": 0, "tokensOut": 0, "limit": 0, "configured": false, "model": "gpt-6.2-sol" },
  "chatScope": "90c858dc890bc056fd0a4460"
}
```

**Example 401**

```json
{ "detail": "Invalid credentials." }
```

| Field | Type | Required | Meaning |
|---|---|---|---|
| login | string | Yes | Account name. |
| role | string | Yes | `rm` or `sme`. |
| active | string | Yes | Active case identifier, `SME` followed by four digits. |
| usage | object | Yes | RM call usage and `limit`, which is `null` when uncapped. Customers receive only `configured` and `available`. |
| chatScope | string | Yes | Separates chat transcripts by session. It grants no access rights. |

<a id="open"></a>

### 2. Open a case

Select the working case and read its current state. Opening a case can show a preliminary cash flow estimate to the RM without starting a full analysis.

**Request**

| Method | URL |
|---|---|
| POST | `/api/open` |

| Location | Parameter | Type | Required | Description |
|---|---|---|---|---|
| Body | `id` | string matching `^SME[0-9]{4}$` | Yes | Case ID. New customers use `SME0000`. |

**Response**

| Status | Response |
|---|---|
| 200 | Case state within the caller’s permissions. |
| 401 | No active session. |
| 404 | Case missing or outside the caller’s scope. |
| 422 | Invalid identifier format. |

**Example 200 · RM opens SME0009, abbreviated**

```json
{
  "id": "SME0009",
  "name": "Phân phối An Phát",
  "industry": "Consumer goods distribution",
  "house": false,
  "scope": "thi_truong",
  "open": 679344000,
  "asof": "2026-12-03",
  "date": "2026-12-25",
  "weeks": 26,
  "rev": 1,
  "consent": true,
  "grantedBy": "[ĐẠI_DIỆN_01]",
  "intake": {
    "status": "idle",
    "locked": false,
    "facts": {}
  },
  "docs": [
    {
      "code": "dk_kd",
      "name": "Business registration certificate"
    }
  ],
  "run": null,
  "draft": null
}
```

| Field | Type | Required | Meaning |
|---|---|---|---|
| id, name, industry | string | Yes* | Identifier, synthetic name and sector. |
| rev | integer | Yes | Case revision. Include it in every case write. |
| consent | boolean | Yes | Consent to use data and check simulated CIC records. |
| scope | string | No | `thi_truong` or `chi_vpbank`. |
| house | boolean | No | Household business indicator. |
| open | integer (VND) | No | Opening usable funds. |
| date | string (YYYY-MM-DD) | No | Critical payment date. |
| intake | object | No | Intake form state (section 4). |
| docs | array | No | Documents and their status. |
| run, draft | object or null | No | Valid analysis and draft advice. |
| signal | object or null | No | [Preliminary cash flow estimate for the RM](#radar). |
| radarAI | boolean | No | Eligible RM case only. Automatic checks are configured. Actual availability also depends on remaining budgets. |

* Without consent, the response contains only `id`, `rev`, `consent`, `grantedBy` and `grantedAt`. Financial data remain hidden while intake awaits RM review.

<a id="radar"></a>

#### 2.1. RM cash flow alerts

For a consenting, in-scope case with an unlocked 26-week schedule, `GET /api/portfolio` returns a `signal` on the row. The same object is available to the RM in the open case state, including `GET /api/current`. Treat a missing or null signal as unavailable. Customers never receive it.

The local screen can return `signal.need` while the row still has `cat="pending"` and `need=null`. Top-level portfolio amounts and counts of completed analyses use saved results only. Screening neither requests a model response nor authorizes a recommendation.

| Signal field | Meaning |
|---|---|
| `asof`, `when` | Forecast reference date (YYYY-MM-DD) and change timestamp (UTC, null for baseline). |
| `first`, `negative` | First negative week (1–26 or null) and number of negative weeks (0–26). |
| `deficit`, `buffer`, `need` | Cash shortfall, safety buffer and projected funding need rounded up to the next million, all in VND. |
| `previousNeed`, `delta` | Previous projection and signed change in VND (`need − previousNeed`). Both are null when there is no comparable estimate. |
| `cat` | Screening category (`urgent`, `soon`, `loss` or `stable`). |
| `kind`, `entryKind` | Origin (`baseline`, `source`, `expense`, `income` or `undo`) and underlying adjustment (`expense`, `income` or null). |
| `week`, `amount` | Adjustment week and positive amount in VND. Both are null when there is no individual adjustment. |
| `sourceChange` | For one aligned weekly source edit only. Includes `kind` (income or expense), `week` and signed `delta` in VND. This is a forecast revision, distinct from `signal.delta`, the change in funding need. |
| `previousFirst` | Prior first negative week, null if the previous schedule had none. Absent without a comparable schedule. |
| `bankChange` | Optional `transactions` and `accounts` flags. Reconcile against the forecast. No account identifiers or transaction rows are exposed. |
| `productChange` | True when a material product change requires the RM to revisit the terms. |
| `autoReview` | Optional RM-only result of the server-side worker, described below. |

**Per-account notifications.** By default, `GET /api/updates` returns the existing revision map. Add `notify=true` for `{"versions":{"SME1091":2},"unread":["SME1091"]}` (abbreviated). Scope, selected group and consent apply to both fields. The same RM account shares read status across sessions. Another RM retains their own unread status. Acknowledging a change leaves the financial revision, open scenarios and chat context intact. An already read or stale acknowledgment returns 409.

**After analysis.** The RM who completed the analysis sees the new baseline. The last matching event remains available in `radarContext` on the open case for follow-up questions. Other RMs can still read it in `signal` until acknowledged. A new event supersedes this context. Withdrawing consent clears it. Neither field is returned to an SME.

**Optional event review.** After a qualifying change, read `signal.autoReview.status` on the open case or portfolio row. It can be `pending`, `ready`, `budget` or `unavailable`. Missing means no automatic review for this event. These states do not change the HTTP status of a successful entry. Poll the case or portfolio while pending, since completion does not advance `rev` or the `/api/updates` counters.

For a rejected review, `unavailable` may include a `reason` code. The codes `tool` and `format` indicate failures in scenario selection or response structure. The codes `timing`, `effect` and `path` indicate disagreement with the computed onset, scenario effect or forecast path. The code `questions` means at least one suggested check failed validation. No rejected text or partial review is returned. Older results and service failures may have no code.

Only `ready` includes `previousFirst` (week or null), `timing` (pre_existing, earlier, later, same_start, buffer_only or closed), `effect` (lower, higher or unchanged), `questions.vi`, `questions.en` and `trial`. The primary trial and each alternative include `tool`, rounded `need` in VND, `first` (week or null) and `negative` (count). A shift includes `amount` in VND, `fromWeek` and `toWeek`. Tools are `shift_entry`, `late_receipt`, `early_receipt` and `without_buffer`. The [opt-in budget and trigger](README.md#radar-check) apply independently of chat. Clients cannot supply these fields or a tool choice.

Additional fields for new completed reviews are listed below. Earlier saved reviews remain readable without recalculation.

| Field | Meaning |
| --- | --- |
| `path` | Updated schedule classified as `clear`, `buffer`, `recovered`, `repeated`, `persistent` or `late_onset`. The last value is reserved for first onset in week 26. |
| `outlook` | First non-negative week after onset (`back` or null), `repeated` boolean, signed `closing` balance, `netOutWeeks` count, largest positive weekly net outflow through the trough (`drain`, zero if absent) and `drainWeek` or null. Amounts in VND. |
| `alternatives` | Zero to three other eligible trials. Each starts from the updated schedule without applying the primary test. |
| `checks` | Three ordered objects with `topic` (receipts, payments or coverage), `vi` and `en`. The first question is also in `questions`. No customer message is sent. |


**Example · SME1091 after a week 4 outflow**

Send `POST /api/adjust` with the current `id` and `rev`, `kind="expense"`, `week=4` and `amount=300`. The request uses **millions of VND**. The following excerpt from the response uses **VND**.

```json
{
  "pendingAnalysis": true,
  "signal": {
    "kind": "expense",
    "entryKind": "expense",
    "week": 4,
    "amount": 300000000,
    "previousNeed": 4035000000,
    "need": 4335000000,
    "delta": 300000000,
    "first": 3,
    "negative": 8
  }
}
```

The change invalidates the previous analysis, draft and any approved or sent advice. `POST /api/ack` clears the unread alert and leaves the estimate available. To undo, send `POST /api/adjust` with the latest `id`, `rev` and `kind="undo"`. Undo restores the figures only. A completed analysis establishes the new baseline. A stale revision or an empty undo history returns 409.

<a id="consent"></a>

### 3. Give or withdraw consent

The customer authorizes or withdraws consent for data use and simulated CIC checks.

**Request**

| Method | URL |
|---|---|
| POST | `/api/consent` |

| Location | Parameter | Type | Required | Description |
|---|---|---|---|---|
| Body | `id` | string | Yes | Customer’s case ID. |
| Body | `rev` | integer ≥ 1 | Yes | Current revision. |
| Body | `give` | boolean | Yes | `true` to grant consent or `false` to withdraw it. |

**Response**

| Status | Response |
|---|---|
| 200 | Updated case state. Withdrawal clears the analysis, draft, delivered advice and intake form. |
| 403 | The caller does not own the case. |
| 409 | Consent is unchanged or `rev` is stale. |
| 422 | New customers (`SME0000`) must give consent during intake. |

<a id="intake"></a>

### 4. Conversational intake

Function 1. Customers describe their situation. The assistant asks questions, tests figures and builds the form. RM actions are limited to `follow` and `review`.

**Request**

| Method | URL |
|---|---|
| POST | `/api/v6/interview` |

| Location | Parameter | Type | Required | Description |
|---|---|---|---|---|
| Body | `id, rev` | string, integer | Yes | Case identifier and current revision. |
| Body | `action` | string | Yes | Customers may use `start`, `answer`, `stop`, `submit`, `edit`, `reset`, `resume`, `quick` and `statement`. RMs may use `follow` and `review`. |
| Body | `text` | string (≤ 450) | No | Customer message for `answer`. |
| Body | `live` | boolean | No | Must be `true` for `answer`. The app has no scripted chat mode. |
| Body | `checked` | boolean | No | Customer confirmation for `start` and `submit`. |
| Body | `topic` | string (≤ 32) | No | RM follow-up topic for `follow`. |
| Body | `reason` | object | No | Reason for a follow-up, allowed only with `follow`. |
| Body | `receipt` | string | No | Receipt from section 5 for `statement`. |

**Response**

| Status | Response |
|---|---|
| 200 | Case state, including the current `intake` form. |
| 403 | Role cannot perform the action. |
| 404 | No intake account for this case. |
| 409 | No open response turn or the conversation has changed. |
| 422 | Missing `live`, invalid format or `reason` supplied outside `follow`. |
| 503 | AI service unavailable, over budget or unconfigured. The turn is unsaved and the customer can retry. |

**Example 200 · SME1339 after `start`, abbreviated**

```json
{
  "id": "SME1339",
  "rev": 2,
  "consent": true,
  "name": "Dịch vụ Bình Minh",
  "house": true,
  "scope": "chi_vpbank",
  "intake": {
    "status": "active",
    "locked": true,
    "facts": {},
    "canContinue": true,
    "missing": [
      "Purpose",
      "Payment due",
      "Payment date",
      "Usable funds",
      "Requested loan",
      "Expected receipt",
      "Collection date",
      "Evidence for receipt",
      "Existing monthly debt payments"
    ],
    "attention": [],
    "identity": {
      "kind": "Household business",
      "industry": "B2B services"
    }
  }
}
```

**Example 503**

```json
{ "detail": "The assistant is temporarily unavailable. This turn was not saved. You can retry." }
```

| `intake` field | Type | Required | Meaning |
|---|---|---|---|
| status | string | Yes | `idle`, `active`, `stopped`, `ready`, `submitted` or `reviewed`. |
| locked | boolean | Yes | `true` while awaiting RM review and financial data remain locked. |
| facts | object | Yes | Facts with sources such as customer declarations, records and documents. |
| missing | array of strings | No | Key fields still missing. |
| attention | array | No | Verification flags, such as revenue discrepancies above 10%. |
| readiness | object | No | Missing items, verification, pause or readiness to submit. |

The intake flow masks names and amounts before sending a statement to the model. Unknown values remain unknown.

<a id="statement"></a>

### 5. Preview a statement

Function 1. The customer previews a statement summary before sharing it. The app saves the summary to the case only when the customer confirms with `statement` in section 4 within five minutes.

**Request**

| Method | URL |
|---|---|
| POST | `/api/interview/statement` |

| Location | Parameter | Type | Required | Description |
|---|---|---|---|---|
| Header | `X-Case-Id` | string | Yes | Case identifier. |
| Header | `X-Case-Rev` | integer | Yes | Current revision. |
| Header | `X-Statement-Type` | string | Yes | `csv`, `xlsx` or text-based `pdf`. |
| Header | `X-Preview-Consent` | string | Yes | Set to `1`. |
| Body | `(file)` | bytes | Yes | Raw file contents, up to 2 MiB. |

**Response**

| Status | Response |
|---|---|
| 200 | `{ "summary": {...}, "receipt": "<signed string>" }` |
| 409 | Stale `rev`. |
| 413 | File exceeds 2 MiB. |
| 422 | Missing consent, invalid file type or incomplete parsing. |
| 429 | Statement reader busy. |

<a id="analysis"></a>

### 6. Run step-by-step analysis

Function 2. The RM runs five steps. Each step returns a `ticket` to use in the next request.

**Request**

| Method | URL |
|---|---|
| POST | `/api/analysis/step` |

| Location | Parameter | Type | Required | Description |
|---|---|---|---|---|
| Body | `id, rev` | string, integer | Yes | Case identifier and current revision. |
| Body | `step` | integer 1–5 | Yes | 1. Forecast 26 weeks. 2. Screen products. 3. Combine borrowing and alternatives. 4. Stress-test the plan. 5. Save. |
| Body | `ticket` | string (32 hex characters) | No | Required from step 2 onward. |
| Body | `live` | boolean | No | Allow the agent to select the stress test at step 4. |
| Body | `limits` | object | No | `early` maximum early collection (million VND, default 2000), `discount` (basis points, default 100), `owner` contribution (million VND, default 0), `defer` payment extension (days, default 30). |

**Response**

| Status | Response |
|---|---|
| 200 | `{ step, ms, ticket, data }`. Step 5 also returns `current` with the case state. |
| 403 | RM access required. |
| 409 | Stale `rev`, expired ticket, intake awaiting review or new customer without baseline data. |
| 429 | Too many concurrent analyses. |

**Example 200 · SME0009 at step 2, abbreviated**

```json
{
  "step": 2,
  "ms": 1.1,
  "ticket": "67fac1eb6a861d2b0b95e1e2f152e958",
  "data": {
    "need": 5306000000,
    "loss": false,
    "grossMargin": 0.2282,
    "opexRatio": 0.148,
    "comparison": "P-VPB-REV costs VND 37,418,202 more than P-MB-WC. Its cost must fall by more than the difference to become cheaper, all else equal.",
    "products": [
      {
        "code": "P-MB-WC",
        "bank": "MB",
        "ok": true,
        "fit": true,
        "issues": [],
        "cost": 238232132,
        "cap": 6064000000,
        "days": 130
      },
      {
        "code": "P-VPB-REV",
        "bank": "VPBank",
        "ok": true,
        "fit": true,
        "issues": [],
        "cost": 275650334,
        "cap": 8000000000,
        "days": 132
      }
    ]
  }
}
```

After step 5 the case includes the following forecast fields.

| Field | Type | Meaning |
|---|---|---|
| cash | integer array (26) | Weekly closing balances in VND. |
| first, negative, low, back | integer or null | First negative week, number of negative weeks, trough week and recovery week. |
| minimum, deficit | integer | Lowest balance and raw shortfall. |
| buffer, need | integer | Cash buffer and funding need rounded up to the next million VND. |
| products | array | Products in scope. `ok` records whether all 10 rules passed. `issues` gives reasons for exclusion. |
| best, vp | object | Leading option and VPBank comparison. |
| decision | string | Preliminary finding, such as deferring a loan recommendation. |
| loss | boolean | Warning about borrowing to cover operating losses. |

<a id="scenario"></a>

### 7. Test a scenario

Function 2. Recalculate a forecast under one assumption while preserving the baseline.

**Request**

| Method | URL |
|---|---|
| POST | `/api/scenario` |

| Location | Parameter | Type | Required | Description |
|---|---|---|---|---|
| Body | `id, rev` | string, integer | Yes | Case identifier and current revision. |
| Body | `kind` | string | Yes | `extend` postpones payment by 1–90 days, `delay` moves collection back 1–26 weeks, `short` collects 0–100%, `owner` adds equity in million VND. |
| Body | `value` | integer 0–100000 | Yes | Value in the units and range specified by `kind`. |

**Response**

| Status | Response |
|---|---|
| 200 | `{ cash, first, low, minimum, back, negative, deficit, need, description }` |
| 403 | RM access required. |
| 409 | Stale `rev`. |
| 422 | Value outside its range or no applicable cash flow to simulate. |

**Example 200 · SME0009 with a 30-day payment extension, abbreviated**

`{"first": 8, "negative": 13, "minimum": -4460055000, "need": 4806000000, "description": "Defer VND 5,779,504,000 by 30 days at no fee."}`

<a id="capacity"></a>

### 8. Check daily repayment capacity

Function 2. Check available cash before payment, a simulated loan schedule of one to six installments, existing debt and household expenses.

**Request**

| Method | URL |
|---|---|
| POST | `/api/capacity` |

| Location | Parameter | Type | Required | Description |
|---|---|---|---|---|
| Body | `id, rev` | string, integer | Yes | Case identifier and current revision. |
| Body | `terms` | object | No | Omit to read saved assumptions. Fields include `amount`, `product`, `draw` and `repay` (YYYY-MM-DD), `periods` (integer 1–6), `owner`, `old` for existing debt (`day`, `principal`, `interest`, `included`), `household`, `delay` and `shock`. |
| Body | `save` | boolean | No | Save internal assumptions and return a new `rev`. Saving does not add them to the advice automatically. |
| Body | `intakeOnly` | boolean | No | Show intake information only. |

**Response**

| Status | Response |
|---|---|
| 200 | Results by payment date. `locked: true` indicates missing baseline data. |
| 403 | RM access or customer consent missing. |
| 409 | Stale `rev`, `terms` supplied while locked, no option to save or an existing draft. |
| 422 | Invalid input or `save` requested without a simulation. An invalid installment count identifies `field` as `terms.periods`. |

**Example 200 · SME1333, abbreviated**

`{"locked": false, "due": "2026-12-05", "open": 42156000, "critical": 437196000, "need": 362000000, "buffer": 30000000, "deficit": 331675000}`

<a id="desk"></a>

### 9. Ask the RM assistant

Function 2. The RM asks a question about the open case. The agent selects a tool. Financial figures come from the verified results.

**Draft AI question** opens an editable question. Only the RM’s send action calls `/api/desk`. The server checks the open case and `rev` and supplies the available [Radar](#radar) figures to relevant tools. The request body takes no `signal` or client-supplied comparison. A successful financial question may save a fresh analysis if the RM lacks a current one.

**Request**

| Method | URL |
|---|---|
| POST | `/api/desk` |

| Location | Parameter | Type | Required | Description |
|---|---|---|---|---|
| Body | `id, rev` | string, integer | Yes | Case identifier and current revision. |
| Body | `question` | string (1–450) | Yes | RM question. |
| Body | `live` | boolean | Yes | Must be `true`. |
| Body | `deep` | boolean | No | Allow an additional independent check. |
| Body | `reset` | boolean | No | Start a fresh context. |

**Response**

| Status | Response |
|---|---|
| 200 | An `application/x-ndjson` stream returns one event per line with progress, tool output and a reply with `facts` and sources. Stream errors take the form `{"kind":"error","status":503,"text":"..."}`. |
| 403 | RM access required. |
| 409 | Stale `rev` or intake awaiting review. |
| 422 | Missing `live` or invalid question. |
| 503 | AI service unavailable before streaming starts. |

Both roles can call `POST /api/v6/chat` with `id`, `rev`, `question` and `live=true` for a single JSON response. Customers may read their own figures. RMs can query authorized cases. For financial questions the RM interface uses `/api/desk` for streamed events. Check that the final event has `kind=result` before treating the turn as successful.

**Before forecasting**. For a consenting linked case, an authorized RM receives `profileCheck` from `GET /api/current`, including missing evidence, intake phase and available checks. While forecasting is locked, the RM sends `POST /api/v6/chat` with `id, rev, question, live=true, profileOnly=true`. The response contains `rev` and `checks` (one or two allowed codes). Customer access returns 403, stale state 409, invalid input 422 and unavailable or invalid AI output 503. Role-specific requests, submissions and checks of sample documents via `POST /api/documents` do not replace submission and RM review of the form.

Only an unrestricted RM receives `newCustomer` with `id` and `phase` at login, in `/api/me` and in `/api/updates?notify=true`. The unlinked form stays outside portfolio rows and CSV.

<a id="draft"></a>

### 10. Draft advice

Use a current analysis to draft advice. The customer cannot see the draft.

**Request**

| Method | URL |
|---|---|
| POST | `/api/draft` |

| Location | Parameter | Type | Required | Description |
|---|---|---|---|---|
| Body | `id, rev` | string, integer | Yes | Case identifier and current revision. |
| Body | `mix` | boolean | No | Use a combination of financing and non-loan options in place of one loan. |
| Body | `early` | object | No | Early collection terms include `amount` (million VND), `discount` (basis points) and `upfront`. |

**Response**

| Status | Response |
|---|---|
| 200 | Case state with `draft.status` set to `pending`. |
| 403 | RM access required. |
| 409 | Intake awaiting review, unresolved question, missing analysis or simulation inconsistent with confirmed customer terms. |

| `draft` field | Type | Meaning |
|---|---|---|
| text | string | Preliminary advice. The bank alone decides whether to grant credit. |
| hash | string | Content digest used to block changes after approval. |
| status | string | `pending`, `approved`, `rejected` or `sent`. |
| mode | string | `GPT` or `LOCAL`. |
| reviewer, approved | string | Reviewer and approval timestamp, available after approval. |

<a id="decision"></a>

### 11. Approve and send advice

The RM decides whether to approve the text. Only the approving RM can send that exact version.

**Request**

| Method | URL |
|---|---|
| POST | `/api/decision` |

| Location | Parameter | Type | Required | Description |
|---|---|---|---|---|
| Body | `id, rev` | string, integer | Yes | Case identifier and current revision. |
| Body | `action` | string | Yes | `approve`, `reject` or `send`. |
| Body | `checked` | boolean | No | Must be `true` for `approve` to confirm RM review. |

**Response**

| Status | Response |
|---|---|
| 200 | Updated case state. After `send` the customer can read the advice and the response includes `sent: { text, when, hash }`. |
| 403 | RM access required. |
| 409 | Missing approval, sender differs from reviewer, draft or intake changed, or a response still needs review. |

**Example 409**

```json
{ "detail": "Review and approve the exact version before sending." }
```

<a id="other"></a>

### 12. Other endpoints

| Method | URL | Caller | Input | Output |
|---|---|---|---|---|
| GET | `/` | Public | — | Web interface |
| GET | `/api/status` | Public | — | `{ app, ready, version, appVersion }` |
| POST | `/api/logout` | Signed in | — | `{ ok: true }` and cookie cleared |
| GET | `/api/me` | Signed in | — | Account details as in section 1 |
| GET | `/api/current` | Signed in | — | Open case state as in section 2 |
| GET | `/api/portfolio` | RM | `group` = `all` or `demo` | Consenting profiles in scope with `id, name, cat, need, first, negative, rev, phase, waiting, alert` and an optional [signal](#radar) |
| GET | `/api/updates` | RM | `group`, `notify` | Revision map or, with `notify=true`, revisions and unread case IDs |
| GET | `/api/export.csv` | RM | `group` | Masked CSV containing ID, category, first negative week, negative week count and need |
| GET | `/api/history` | RM | — | Activity log with actor, timestamp, event and digest |
| POST | `/api/interview/brief` | RM | `id, rev, live` | AI assessment of a submitted intake or a notice |
| POST | `/api/interview/report` | RM | `id, rev, version, printing` | Report for an intake version |
| POST | `/api/documents` | RM (`request`, `verify`), customer (`submit`) | `id, rev, code, action` | Document state from missing to requested, received and checked |
| POST | `/api/review` | RM | `id, rev, live, limits` | Full analysis in one request |
| GET | `/api/analysis/history` | RM | — | Saved analyses |
| POST | `/api/analysis/restore` | RM | `id, rev` | Reopened saved analysis |
| POST | `/api/analysis/cancel` | RM | `id, rev` | Analysis stopped |
| POST | `/api/early` | RM | `id, rev, early` | Cost and impact of early collection |
| GET | `/api/radar/batch` | RM | `group=all` or `demo` → eligible IDs, names, case revisions and saved test entries in scope. |
| POST | `/api/radar/batch/preview` | RM | `rows` → `ticket` and one comparison per SME, no financial write or model call. |
| POST | `/api/radar/batch/apply` | RM | `ticket` from preview → `revisions` and `undo` ticket. |
| POST | `/api/radar/batch/undo` | RM | `ticket` from apply → `revisions` with `undo=null`. Restores entries only. |
| POST | `/api/adjust` | RM | `id, rev, kind` (`income`, `expense`, `undo`). For income and expenses, supply `week` 1–26 and `amount` 1–100,000 in millions of VND. | Updated case with a [fresh estimate](#radar) |
| POST | `/api/ack` | RM | `id, rev` | Change alert acknowledged |
| POST | `/api/exchange` | Both | `id, rev, action` (`ask`, `reply`, `attach`, `accept`, `return`, `cancel`), `topic` (`source`, `early`, `defer`, `owner`, `cut`), optional `reply` | Request and receive customer confirmation of assumptions |
| POST | `/api/v6/chat` | Both | `id, rev, question, live=true` | Read-only answer, selected tool and sources |
| POST | `/api/forward` | Customer | `id, rev` | Requires an existing session `transfer` or returns 403. Chat v6 creates no transfer. Submit the intake through `/api/v6/interview` with `action=submit` and `checked=true`. |

<a id="conventions"></a>

## 13. Conventions

- **Client.** The web interface in `static/` calls the same host, `http://127.0.0.1:8719`.
- **Authentication.** Use the `vk` cookie from section 1. Every non-GET request requires `X-Von-Kip: 1`. If present, `Origin` must match the host and port. Failure returns 403.
- **Roles.** An `rm` works within an all-provider or VPBank-only scope. An `sme` can use only their own case. An unauthorized role returns 403.
- **Revision.** Include the current `id` and `rev` with case writes. A stale revision returns 409. Fetch `GET /api/current`, reconcile changes and then retry.
- **Formats.** A request receives one HTTP response. Data use UTF-8 JSON except for the HTML interface, `/api/export.csv` (CSV), `/api/desk` (NDJSON) and the uploaded file body of `/api/interview/statement`.
- **Required fields.** Send all required fields and any fields needed for the selected action. Undeclared fields return 422.
- **Units.** Use the exact field names shown, including `camelCase`. Monetary amounts are integer VND unless marked in millions. Discounts may use basis points. Structured dates use YYYY-MM-DD. Chat accepts DD/MM/YYYY. Timestamps use ISO 8601 UTC. Weeks run from 1 to 26, with week 1 covering 3–9 December 2026.
- **Errors.** JSON errors use `{ "detail": "<message>" }` with `Content-Type: application/json`. A field-specific error can include `field`. The app does not implement RFC 9457 Problem Details.
- **Model output.** The OpenAI key stays on the server. Responses must satisfy the JSON schema and evidence checks. An unsupported turn fails after the allowed repair attempt. Only the verified recovery branch may return a labeled calculation preview after a rejected narrative. Rejected text is discarded.

<a id="codes"></a>

## 14. Status codes

| Code | Meaning |
|---|---|
| 200 | Success. Check stream events for `/api/desk`. |
| 401 | Invalid credentials or expired session. |
| 403 | Missing `X-Von-Kip`, origin mismatch, wrong role, missing consent (`CONSENT_REQUIRED`) or prohibited transition. |
| 404 | Missing resource or a case outside the caller’s scope. |
| 409 | Stale `rev`, switched case, unreviewed intake, unapproved delivery or changed draft. |
| 413 | File larger than 2 MiB. |
| 422 | Invalid format, unknown field or out-of-range value. |
| 429 | Login, statement reader or analysis request limit reached. |
| 500 | Unexpected server error. |
| 503 | Source data changing or AI service unavailable, over budget or unconfigured. |

### Optional local test ledger

Requires an RM and process flag `VK_RADAR_BATCH=1` on SQLite. RM metadata includes `batchEnabled=true` only when available. The preview accepts 1–30 rows. Supply `id`, `rev`, `kind` (income or expense), integer `week` (1–26) and integer `amount` (1–100000 million VND). An optional zero-based `index` replaces an existing adjustment. Omit it or use null to append. This editor cannot change a source transaction. Up to 100 saved adjustments per case.

Each preview result includes `id`, `count`, `edits`, `before` and `after` (need in VND, first, negative and low), `reason` (amount, onset, crossing or null) and estimated `status` (eligible, unchanged, budget or disabled). Tickets are session-bound, single-use, stored in process for up to 15 minutes and invalid after restart. The server rechecks scope, consent, intake and each revision before committing any case. Stale or invalid confirmation or revision returns 409, unavailable or revoked access 403, out-of-scope case 404 and invalid entries 422. Batch publication does not switch the active case.

A single addition retains the individual cash event. Edits and multiple rows for one SME carry `kind=batch`, `batchCount`, `editedCount` and `batchChanges` (week, kind, signed delta in VND). For a new successful batch review, `autoReview.batchStartWeek` is the earliest week with a nonzero difference in either weekly total, or null when there is none. It is computed over all differences. The single-entry `signal.week` and `signal.amount` remain null. Undo carries `kind=batch_undo`. Never treat an edit as a second payment. Check actual `autoReview` status from the portfolio after commit.
