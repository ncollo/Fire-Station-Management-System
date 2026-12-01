# Audry US1 frontend peer-review checklist

| File/function | Issue or review point | Severity | Recommended correction | Test evidence | Review status | Human reviewer | Approval |
|---|---|---:|---|---|---|---|---|
| `templates/dispatch.html` | Semantic form labels, table headings, live regions | — | Confirm with keyboard and screen-reader review | Pending running app | Pending | Not assigned | Pending |
| `static/js/dispatch.js` / `validate` | Required fields show field-level errors | — | Verify against approved API contract | Pending browser test | Pending | Not assigned | Pending |
| `static/js/dispatch.js` / `loadIncidents` | Handles loading, empty, HTTP and network failures | — | Verify response envelope against contract | Pending backend | Pending | Not assigned | Pending |
| `static/js/dispatch.js` / timer functions | One timer, warning at 45s, target at 60s, backend duration preferred | — | Verify with controlled API responses and clock | Pending browser test | Pending | Not assigned | Pending |
| `static/js/dispatch.js` / `incidentRow` | API values are inserted with `textContent` | — | Confirm XSS regression case | Pending browser test | Pending | Not assigned | Pending |
| `static/css/dispatch.css` | Responsive layout, contrast, focus states | — | Check target viewport sizes | Pending visual review | Pending | Not assigned | Pending |

This checklist intentionally contains no fabricated approval or reviewer names.
