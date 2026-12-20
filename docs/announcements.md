# Announcements data

`unidesk/announcements.json` is the only source of announcements for UniDesk. It is published over GitHub Pages at `https://open-source-uom.github.io/unios-apps-data/unidesk/announcements.json`. The client requests that URL once per launch, with an 8 second timeout, and falls back to its local cache when the request fails. The custom domain `data.unios-project.eu` does not resolve yet; issue #1 tracks it.

## Add an announcement

1. Append an object to the `announcements` array:

```json
{
  "schema_version": 1,
  "announcements": [
    {
      "published_at": "2026-12-10T09:00:00Z",
      "title": "Νέα ανακοίνωση",
      "body": "Κείμενο που θα δουν οι φοιτητές."
    }
  ]
}
```

2. Validate: `python3 scripts/validate_announcements.py`
3. Commit and push:

```
git add unidesk/announcements.json
git commit -m "unidesk: add announcement for 2026-12-10"
git push
```

4. Watch the Actions run, then check `curl -sI https://open-source-uom.github.io/unios-apps-data/unidesk/announcements.json | head -1` for `HTTP/2 200`.
5. Users see it on their next UniDesk launch. No restart, no refresh.

## Rules

- `schema_version`: once per file, never per item. The client assumes 1 when an item omits it, and skips items above the version it supports.
- `title`, `body`: non-empty strings. `body` at most 4000 characters, otherwise the client drops the item.
- `published_at`: UTC ISO 8601. Order in the array does not matter, the newest timestamp wins.
- Ten items at most. Past ten, remove the oldest.
- No other fields. `author`, `url`, `expires_at`, `priority`, `pinned` and `id` were deliberately left out.

## The deploy fails on

- empty `title` or `body`
- a `body` over 4000 characters
- a `published_at` that cannot be parsed
- two items with the same `published_at`
- more than ten announcements
- a newest `published_at` older than the previous commit

The last rule stops a payload that would silently show an older announcement. For a deliberate correction, put `[allow-rewind]` in the commit message.

## Checking locally

```
python3 scripts/validate_announcements.py
python3 scripts/validate_announcements.py --payload /tmp/candidate.json
python3 scripts/validate_announcements.py --payload /tmp/candidate.json --prev unidesk/announcements.json
```

It prints `ok: N announcement(s), newest <timestamp>` and exits 0, or `error: ...` and exits 1. Standard library only.

## When it breaks

| Symptom | Cause |
|---|---|
| `HTTP/2 404` | Pages Source is not set to `GitHub Actions`, or the deploy never ran |
| `invalid payload` | The file is empty or not valid JSON |
| `moved backwards` | The newest `published_at` went back in time; use `[allow-rewind]` if deliberate |
| UniDesk shows the old text | The fetch failed and the cached copy is still in place |

## What UniDesk renders

The newest announcement, on its own page reached from the Announcements row below the navigation grid: title, date, body. Showing the last three is a follow-up.
