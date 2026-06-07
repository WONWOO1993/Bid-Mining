---
title: "Secret display toggles are not storage encryption"
date: "2026-06-06"
category: "best-practices"
problem_type: "best_practice"
module: "ui/main_window"
tags:
  - "api-key"
  - "secret-handling"
  - "desktop-ui"
---

# Secret Display Toggles Are Not Storage Encryption

## Context

The API key field needed a user-controlled way to confirm the original value after entry. The UI now masks the value by default and provides a `보기`/`숨김` toggle next to the input.

## Guidance

Treat secret display controls as a screen-level visibility feature only. Use `QLineEdit.Password` by default, switch to `QLineEdit.Normal` only while the user explicitly asks to view the value, and label the control so the user can return to the masked state.

Do not describe this as encryption. If the stored settings file still contains the value in plain text, the user guide and security notes should say that clearly.

## Why This Matters

Users often need to verify long API keys, especially when authentication errors occur. A show/hide toggle reduces copy mistakes without implying that local storage has become safer.

Conflating masking with encryption creates a security misunderstanding. Future changes that require actual secret protection should address the storage layer separately, for example with Windows Credential Manager or DPAPI-backed storage.

## When to Apply

Apply this pattern to API keys, SMTP passwords, tokens, and similar fields in desktop forms.

Use separate requirements, implementation, and tests when the goal is encrypted storage rather than temporary on-screen masking.
