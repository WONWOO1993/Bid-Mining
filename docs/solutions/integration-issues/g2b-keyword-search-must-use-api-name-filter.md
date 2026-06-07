---
title: "G2B keyword search must use API notice-name filters"
date: "2026-06-06"
category: "integration-issues"
problem_type: "integration_issue"
module: "g2b_client"
tags:
  - "g2b"
  - "keyword-search"
  - "pagination"
---

# G2B Keyword Search Must Use API Notice-Name Filters

## Problem

The app previously fetched only the first page of date-based bid notices and then filtered those rows locally. A keyword such as `위성` could return only one row even when more matching notices existed in G2B.

## Root Cause

The API request did not send the notice-name search parameter such as `bidNtceNm`, and it did not read all pages from `totalCount`. Local filtering can only inspect rows that were already downloaded.

## Solution

Pass each active keyword to the API's name field for the selected notice type, then collect every page until `pageNo` reaches the page count derived from `totalCount`.

For bid notices, use `bidNtceNm`. For pre-spec notices, use `bfSpecNm`. Normalize all response shapes into the shared `BidNotice` model with `notice_type` set.

## Prevention

When adding a new G2B notice type, identify three things before wiring it into the UI:

- the service base URL
- the operation name per business category
- the API field that searches 공고명 or 사업명

Add tests that verify the keyword parameter is sent and that all pages are fetched from `totalCount`.
