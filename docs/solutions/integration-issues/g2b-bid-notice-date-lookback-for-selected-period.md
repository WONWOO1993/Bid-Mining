---
title: G2B bid notices can disappear when the selected period starts after the posting date
date: 2026-06-06
category: integration-issues
module: g2b_client
problem_type: integration_issue
component: service_object
symptoms:
  - Bid notice type is checked but only pre-spec notices appear in results.
  - Notices whose names match the keyword are missing when their posting date predates the selected start date.
root_cause: logic_error
resolution_type: code_fix
severity: high
tags: [g2b, bid-notice, date-range, keyword-search, demand-institution]
---

# G2B bid notices can disappear when the selected period starts after the posting date

## Problem
The app can show pre-spec notices while omitting matching bid notices even when both `사전규격공개` and `입찰공고` are checked. This is especially visible for bid notices whose deadline is still current but whose posting date is earlier than the selected collection period.

## Symptoms
- `입찰공고` is selected in settings, but the result table contains only `사전규격공개`.
- A known matching notice such as `(용역)후속 산림위성 임무도입 및 개발사양 설계 연구` can be missed when searching for `산림위성`.

## What Didn't Work
- Checking only the UI checkbox flow is insufficient. The selected notice types were already passed into `fetch_selected_notices()`.
- Matching against the returned notice names is also insufficient when the API response itself does not contain the bid notice due to the date window.

## Solution
Keep the bid notice API lookback active for all filtered bid searches, not just notice-name keyword searches.

Before:

```python
if keyword and search_kind == "keyword" and endpoint_config.keyword_lookback_days > 0:
    query_start_date = start_date - timedelta(days=endpoint_config.keyword_lookback_days)
```

After:

```python
if keyword and endpoint_config.keyword_lookback_days > 0:
    query_start_date = start_date - timedelta(days=endpoint_config.keyword_lookback_days)
```

Regression tests should assert:
- `사전규격공개` and `입찰공고` selected together call both API services.
- Bid notice keyword searches send a widened `inqryBgnDt`.
- Bid notice demand-institution searches also send a widened `inqryBgnDt`.

## Why This Works
The bid notice endpoint uses `inqryDiv=1`, which queries by posting date. Users often interpret the selected period as the active collection window, but bid notices can remain relevant after their posting date. Widening the API date window for filtered bid searches allows the app to retrieve those notices, then local keyword or demand-institution matching keeps the final result relevant.

## Prevention
- When adding a new G2B notice type, document which date field its API uses for `inqryBgnDt`.
- Add tests for API request parameters, not only parsed response fields.
- Keep known real-world notice examples in regression tests when they expose date-window assumptions.

## Related Issues
- `docs/solutions/integration-issues/g2b-keyword-search-must-use-api-name-filter.md`
- `docs/solutions/integration-issues/g2b-pre-spec-links-and-parallel-fetching.md`
