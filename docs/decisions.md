# Decisions

A log of the trade-offs made while building LineScout.
Each entry records the date, status, context, options considered, decision, reasons and downsides.

## 001: Install the project in editable mode

- **Date:** 2026-12-22
- **Status:** Accepted
- **Context:** LineScout needs its own code and its development tools installed in the virtual environment.
- **Options considered:**
  - install the tools one by one with pip
  - list them in `pyproject.toml` and install the project normally
  - list them in `pyproject.toml` and install the project in editable mode
- **Decision:** List the tools as a `dev` group in `pyproject.toml` and install with `pip install -e ".[dev]"`.
- **Why:** One command sets up everything, the tool list is recorded in the repo for anyone else, and editable mode means code changes apply straight away without reinstalling.
- **Downsides:**
  - Tool versions aren't pinned, so a future update could change behaviour.
  - Developers need to remember the `-e` and `[dev]` parts of the install command.

## 002: Use Ruff with the `E`, `F`, `I`, `B` and `UP` rule groups

- **Date:** 2026-12-22
- **Status:** Accepted
- **Context:** LineScout needs common mistakes caught early, and a consistent code style so other developers can read it easily.
- **Options considered:**
  - use separate tools such as Flake8 and isort
  - use Ruff with only its default rules, `E` and `F`
  - use Ruff and add `I`, `B` and `UP` to the defaults
  - use Ruff and turn on every rule group
- **Decision:** Use Ruff and add `I`, `B` and `UP` to the defaults.
- **Why:** Ruff covers the same checks as several separate tools on its own, reducing dependencies and keeping all settings in `pyproject.toml`. Adding `I`, `B` and `UP` to the defaults catches likely bugs, keeps imports tidy and keeps syntax modern. Turning on every group would add a lot of warnings for a small, single-developer project, many about style rather than real problems.
- **Downsides:**
  - Ruff is installed as two separate copies, one in the virtual environment and the other in pre-commit. If they become different versions, they could disagree about what's wrong, so code could pass one check but fail the other.
  - Bugs that only other rule groups detect could be missed, though more groups can be added later if needed.

## 003: Run mypy in strict mode

- **Date:** 2026-12-22
- **Status:** Accepted
- **Context:** Python only finds type mistakes when the code runs. LineScout passes data between many parts, so those mistakes need to be caught before execution.
- **Options considered:**
  - use no type checker
  - use mypy in default mode
  - use mypy in strict mode
  - use Pyright
- **Decision:** Run mypy in strict mode as the project's type checker, set with `strict = true` in `pyproject.toml`.
- **Why:** The type checker mypy is a long-established standard. Pyright already runs in VS Code through Pylance, so using mypy adds a second layer of checking. Strict mode leaves nothing unchecked as type hints are required on every function. FastAPI and Pydantic are built around type hints, so LineScout will use them anyway. It is much easier to start strict than to add type hints to an existing codebase later. Additionally, typed code is easier for other developers to read because the types identify what each function expects and returns.
- **Downsides:**
  - Strict mode means that every function needs hints, including small helper functions and tests. More time will be spent writing type hints and less on adding features.
  - Some libraries don't include type hints, so strict mypy might report errors about them even when the code is fine. Fixing this needs extra stub packages, or settings telling mypy to ignore those libraries.
  - Pyright and mypy can occasionally disagree, so VS Code might show no warning while mypy's check fails.

## 004: Create a merge commit when merging a pull request

- **Date:** 2026-12-23
- **Status:** Accepted
- **Context:** GitHub offers three ways to merge a pull request. One goal of this project is to track the work done in as much detail as possible using GitHub, so the timeline of LineScout's creation can be reviewed easily.
- **Options considered:**
  - create a merge commit
  - squash and merge
  - rebase and merge
- **Decision:** Create a merge commit when merging a pull request. The commit message attached to a merge is left as default.
- **Why:** The tracking of LineScout's history should be as extensive as possible. Merge commits mean the `main` branch keeps all commits from a merging branch, and each merge commit marks where a pull request came in, grouping its commits together. Anyone reviewing the history will be able to see every detailed step that was carried out in development, and the groups these steps belong to. The commit message is left as default because it's GitHub's standard.
- **Downsides:**
  - A merge commit adds an extra commit to `main` each time a pull request is merged, and small fix commits like removing spelling errors in documents stay in the history. This could introduce clutter as the project grows.
  - The history for merge commits might not be as easy to read as with the rebase method. Rebase uses a more linear approach whereas with merge commits, the history branches and joins at every merge.

## 005: Set the timeout for TfL requests explicitly to 5 seconds

- **Date:** 2026-12-26
- **Status:** Accepted
- **Context:** The TfL client calls TfL's API, and the background worker will poll it every 30 seconds. If TfL responds slowly or not at all, a request without a time limit could hang, leaving data stale and letting requests pile up.
- **Options considered:**
  - httpx2's default
  - an explicit 5 seconds
  - an explicit 10 seconds
- **Decision:** Set the timeout for TfL requests explicitly to 5 seconds.
- **Why:** The API request was run 10 times and the slowest response time was 0.24 seconds. Given that the background worker will have a 30-second polling interval, setting the timeout to an explicit 5 seconds seems reasonable, to give enough time for a response, while also avoiding overlapping requests. Setting it explicitly makes the value visible in the code and stops it changing if httpx2's default changes.
- **Downsides:**
  - If TfL is slower than 5 seconds, the background worker's poll fails and the data stays one interval older. That's most likely during a major disruption, exactly when users care most about the information.
  - The measurement to find the slowest time only consisted of 10 requests from one connection at one time of day. It may not reflect peak times.

## 006: Raise a single LineScout exception for TfL failures

- **Date:** 2026-12-26
- **Status:** Accepted
- **Context:** Requests to TfL can fail: TfL may be down, a request may time out, or TfL may return an error response. The worker and endpoints that use the client need a consistent way to know a request failed, without the app crashing.
- **Options considered:**
  - letting httpx2's errors pass through
  - returning an empty list
  - raising LineScout's own exception
- **Decision:** Raise a single LineScout exception for TfL failures.
- **Why:** Returning an empty list could give the impression that there is no outage when one exists, since an empty list looks the same as real data with no lines. Passing httpx2's errors through means every caller has to know httpx2's several exception types, so the rest of the app depends on httpx2. The code could break if httpx2's exception types change. Raising LineScout's own exception gives callers one error type to handle, and lets each decide what to do, like keeping the last cached data.
- **Downsides:**
  - The original httpx2 error is only visible if it's chained to LineScout's exception.
  - Every caller has to remember to catch the exception or the error goes unhandled.

## 007: Send LineScout's TfL API key in a header

- **Date:** 2026-12-27
- **Status:** Accepted
- **Context:** LineScout's TfL API key has to be sent with every request, and TfL's documented way is as a URL parameter. httpx2's error messages include the full URL, and decision 006 chains those errors into tracebacks and logs, so the documented method would expose the secret key whenever a request failed.
- **Options considered:**
  - send LineScout's TfL API key as a URL parameter, as TfL documents
  - send LineScout's TfL API key in a header
- **Decision:** Send LineScout's TfL API key in a header.
- **Why:** httpx2's error messages don't include request headers, so a key sent in a header won't be logged through the chained errors from 006. TfL doesn't document a header for this API, so it was tested: a fake key was used for both the header and URL methods, and a 429 error code was returned, while a request with no key returned 200. This showed TfL reads the key from the header, although undocumented.
- **Downsides:**
  - TfL doesn't document the header for this API, so it could stop working without notice.
  - If TfL ever stopped reading the header, requests wouldn't fail; TfL would treat them as anonymous. LineScout would have lower rate limits and the change wouldn't show up as an error.
