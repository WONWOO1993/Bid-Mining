---
title: "Qt synchronous actions need a visible loading state"
date: "2026-06-06"
category: "best-practices"
problem_type: "best_practice"
module: "ui/main_window"
tags:
  - "qt"
  - "desktop-ui"
  - "loading-state"
  - "user-feedback"
---

# Qt Synchronous Actions Need A Visible Loading State

## Context

The G2B collection action performs network work from the main window flow. Without explicit UI feedback, the user can click `공고 수집` and see no visible response while the request is in progress.

## Guidance

Before starting a synchronous long-running action, update the UI state first:

- show a loading label near the affected area
- disable the initiating button
- set a wait cursor
- call `QApplication.processEvents()` so the pending repaint happens before the blocking work starts
- restore the state in a `finally` block

## Why This Matters

Qt widgets do not repaint while the main thread is busy. Setting a label after a request starts is too late because the event loop cannot draw it until the work is already finished.

Putting the reset in `finally` prevents the UI from staying disabled after API errors.

## When to Apply

Apply this to API requests, file exports, mail sending, and any future synchronous action that can take more than a short moment.

For longer or cancellable operations, move the work to a worker thread instead of relying only on `processEvents()`.
