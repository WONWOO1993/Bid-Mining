# G2B Bid Monitor Desktop App Design

## Summary

Build a Windows desktop program that collects bid notices from Korea ON-line E-Procurement System, G2B, using the official public data OpenAPI, matches user-managed keywords against notice fields, ranks relevance, displays the results, exports them to Excel, and optionally sends the Excel file by email.

The first implementation will be a Python desktop application. Python is appropriate because the required work is API integration, local configuration, table-oriented UI, Excel generation, and SMTP email delivery. These are mature, low-risk areas in the Python ecosystem.

## Goals

- Run on Windows as a user-facing desktop application.
- Let users add, remove, enable or disable keywords, and mark each keyword as important or normal.
- Store the public data API service key in application settings.
- Query G2B bid notices through the official public data API, not browser scraping.
- Show core bid notice fields:
  - business category
  - bid notice number and sequence
  - bid notice name
  - announcing institution
  - demand institution
  - bid close date and time when available
- Match active keywords against relevant notice text fields.
- Show matched important keywords, matched normal keywords, and a relevance grade.
- Export the current result set to an Excel file.
- Send the Excel file by email through user-provided SMTP settings.

## Non-Goals For First Version

- Automatic unattended scheduled collection.
- Multi-user server operation.
- Web service deployment.
- Bid participation workflow.
- Full-text crawling of attached bid documents.
- Login-based scraping from the G2B website.

The design should leave room for Windows Task Scheduler integration later, but the first version is manually operated from the desktop UI.

## Data Source

Use the public data service `조달청_나라장터 입찰공고정보서비스`.

Known API characteristics:

- API type: REST.
- Data formats: JSON and XML.
- Base service exposes separate operations by business category such as construction, goods, service, and foreign procurement.
- The application must call the operation that matches the selected business category.
- The public data API service key is required and will be entered by the user in settings.

The application should prefer JSON responses where supported.

## Application Architecture

Use Python with PySide6 for the desktop UI.

Recommended package structure:

```text
g2b_info_system/
  pyproject.toml
  README.md
  src/
    g2b_info_system/
      __init__.py
      app.py
      config.py
      models.py
      storage.py
      g2b_client.py
      keyword_matcher.py
      excel_exporter.py
      email_sender.py
      ui/
        __init__.py
        main_window.py
  tests/
    test_keyword_matcher.py
    test_excel_exporter.py
```

### UI Layer

The UI provides:

- Settings area:
  - public data API service key
  - default lookup period
  - business categories to query
  - SMTP host, port, sender, recipient, and authentication settings
- Keyword management:
  - keyword input
  - keyword importance selection
  - keyword list
  - enable or disable each keyword
  - delete keyword
- Search controls:
  - date range
  - business category selection
  - fetch button
- Results table:
  - business category
  - notice number and sequence
  - notice name
  - announcing institution
  - demand institution
  - bid close date and time
  - matched keywords
  - relevance
- Actions:
  - export to Excel
  - send current results by email

### G2B Client

`g2b_client.py` owns API calls and response parsing.

Responsibilities:

- Build requests for selected business categories.
- Include the user-provided service key.
- Apply date range and pagination parameters.
- Normalize API responses into internal `BidNotice` objects.
- Handle empty responses, API errors, network errors, and malformed responses.

The client must keep API-specific field names contained in this module so the rest of the application works with stable internal models.

### Models

`models.py` defines internal data structures:

- `Keyword`
  - text
  - enabled
  - importance: `important` or `normal`
- `BidNotice`
  - business category
  - notice number
  - notice sequence
  - notice name
  - announcing institution
  - demand institution
  - bid close date time
  - raw source fields if needed for troubleshooting
- `MatchedBidNotice`
  - `BidNotice`
  - matched important keywords
  - matched normal keywords
  - relevance grade

### Keyword Matcher

`keyword_matcher.py` matches enabled keywords against normalized searchable text.

Searchable fields:

- notice name
- business category
- announcing institution
- demand institution
- optional extra text fields returned by the API if useful and stable

Matching rules:

- Case-insensitive for English text.
- Whitespace-trimmed keywords.
- Duplicate normalized keyword text is counted once per notice.
- If the same keyword exists as both important and normal, the important keyword wins.
- Disabled keywords are excluded.
- A keyword counts once per notice even if it appears multiple times.
- Important keyword matches are evaluated separately from normal keyword matches.

Initial relevance rules:

| Important keyword matches | Normal keyword matches | Relevance |
| --- | --- | --- |
| 0 | 1 | 하 |
| 0 | 2 or more | 중하 |
| 1 | 0 | 중 |
| 1 | 1 or more | 중상 |
| 2 or more | 0-1 | 중상 |
| 2 or more | 2 or more | 상 |

Notices with zero matched keywords are hidden by default. A later UI option can expose all notices if needed.

### Storage

`storage.py` stores local settings and keywords.

Use a local JSON file in the user's application data directory. The first version may use plain JSON for simplicity.

Stored values:

- API service key
- selected business categories
- default lookup period
- keywords
- SMTP settings

Sensitive values such as SMTP password and API key should be isolated in the settings model so Windows Credential Manager support can be added later without changing UI behavior.

### Excel Export

`excel_exporter.py` creates an `.xlsx` file from the current matched result set.

Columns:

- 업무
- 공고번호-차수
- 공고명
- 공고기관
- 수요기관
- 입찰마감일시
- 중요 키워드
- 일반 키워드
- 연관성

Formatting:

- Header row bold.
- Auto filter enabled.
- Reasonable column widths.
- Generated timestamp in the filename by default.

### Email Sending

`email_sender.py` sends the generated Excel file as an attachment.

Inputs:

- SMTP host
- SMTP port
- TLS usage
- sender email
- recipient email
- username
- password
- subject
- body
- attachment path

The send action should fail clearly if SMTP settings are incomplete. The application should not silently retry email delivery.

## Error Handling

Expected user-facing errors:

- Missing API service key.
- API authentication failure.
- API quota or service error.
- Network connection failure.
- No notices returned for selected filters.
- No keyword matches found.
- Excel file write failure.
- SMTP configuration error.
- SMTP authentication or delivery failure.

Errors should be shown in the UI with actionable messages. Detailed exception text can be logged locally for troubleshooting.

## Testing Strategy

Unit tests:

- Keyword normalization.
- Duplicate keyword handling.
- Disabled keyword exclusion.
- Important and normal keyword separation.
- Relevance grade mapping.
- Matching across notice fields.
- Excel column generation.

Integration-style tests:

- G2B client response parsing using stored sample JSON fixtures.
- Email sender can be tested with mocks, not real SMTP credentials.

Manual verification:

- Start application on Windows.
- Save settings.
- Add and remove keywords.
- Fetch notices using a valid service key.
- Confirm matched results appear in the table.
- Export Excel and open it.
- Send test email with a known SMTP account.

## Packaging

Use PyInstaller for Windows executable packaging after the application works in source form.

Packaging target:

- Single executable or folder-based executable depending on dependency behavior.
- Include README instructions for API key and SMTP setup.

## Implementation Order

1. Create Python project skeleton.
2. Define models and storage.
3. Implement keyword matcher with tests.
4. Implement Excel exporter with tests.
5. Implement G2B client with sample response parsing.
6. Build PySide6 main window.
7. Wire fetch, match, table display, and export.
8. Add SMTP email sending.
9. Add packaging instructions.

## Open Decisions

- Exact G2B API operation names and response fields must be confirmed while implementing `g2b_client.py`.
- Secure storage can start as local JSON but should be upgraded if the program will store real SMTP passwords long-term.
- Automatic scheduled execution is intentionally deferred until the manual desktop workflow is verified.
