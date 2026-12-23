---
name: gmail-sentiment-analysis
description: Connects to a Gmail account, pulls email threads within a given date range (optionally filtered by sender, subject, or any Gmail search operator), and analyzes the emotional tone of each exchange — flagging which conversations were positive, negative, neutral, or mixed. Use this whenever the user wants to review their Gmail inbox for tone or sentiment, check how a relationship or negotiation with a specific contact has been going over email, spot which email threads turned tense or hostile, get a mood/vibe check on recent correspondence, or otherwise wants sentiment analysis, tone analysis, or an emotional summary of their email. Trigger on requests like "how have my emails with X been going," "were my emails with the client positive or negative last month," "scan my inbox for tense conversations," or "sentiment analysis on my Gmail." Requires network access and Gmail OAuth (see Setup) — not usable in network-restricted sandboxes.
---

# Gmail Sentiment Analysis

This skill fetches real Gmail data with a small Python script, then relies on
Claude's own reading of the conversation to judge tone — sentiment in email is
often about subtext (passive-aggressive politeness, escalating terseness,
warmth that cools) that a keyword-based sentiment scorer would miss. The
script's only job is to reliably get the right emails into a structured,
chronological format; the judgment call belongs to Claude.

## When this skill can't run

The scripts need outbound network access to talk to the Gmail API. If you're
running in an environment where network calls to `googleapis.com` aren't
available (e.g. some sandboxed claude.ai web sessions), tell the user this
skill needs to run somewhere with network access — Claude Code, Claude
Desktop, or Cowork — and offer to walk them through it there instead of
silently failing partway through.

## Setup (first time only, per Google account)

Check whether the user already has `credentials.json` and a valid
`token.json`. If not, walk them through `SETUP.md` (Step 3) —
it's a one-time process to create a read-only OAuth client in Google Cloud
Console. Once they have `credentials.json`, run:

```bash
pip install --break-system-packages -r requirements.txt
python scripts/gmail_auth.py --credentials /path/to/credentials.json --token /path/to/token.json
```

This opens a browser for the user to sign in and grant read-only Gmail
access, then caches the token so this step isn't needed again (until the
token is revoked or expires).

## Workflow

### 1. Fetch the emails

Ask the user (if not already given) for the date range and, optionally, any
narrowing filter (a specific sender/contact, subject keyword, label, etc.).
Then run:

```bash
python scripts/fetch_emails.py \
  --start 2026-06-01 --end 2026-06-30 \
  --query "from:client@example.com" \
  --output /tmp/emails.json \
  --credentials /path/to/credentials.json --token /path/to/token.json
```

- `--start`/`--end` are inclusive calendar dates (`YYYY-MM-DD`).
- `--query` accepts any Gmail search operator the user could type into Gmail
  search (`from:`, `to:`, `subject:`, `label:`, `-in:promotions`, etc.) — pass
  through whatever narrows the results the way the user wants. Leave it empty
  to scan the whole mailbox for the date range.
- Default cap is 200 messages (`--max-messages`). If the output reports
  `"truncated": true`, tell the user and suggest narrowing the range/query or
  raising the cap.

The script groups messages into **threads** (email exchanges), sorted
chronologically within each thread, and writes JSON to `--output`. Read that
file next.

### 2. Read and analyze

Read the JSON output. For **each thread**, read the full back-and-forth (not
just the first message) and judge:

- **positive** — warm, appreciative, enthusiastic, or a conflict that gets
  resolved amicably by the end
- **negative** — frustrated, complaining, hostile, escalating, or a dispute
  that stays unresolved or curt
- **neutral** — purely transactional/informational, no discernible emotional
  charge either way
- **mixed** — starts one way and clearly shifts (e.g. cordial then curt, or
  tense then resolved) — note the shift rather than forcing a single label

Base the call on the actual content and tone, not just surface positive/negative
words — a short, cold "Noted." reply can be more negative than a long polite
email that happens to contain the word "issue." When useful, note *why* —
e.g. "reply time dropped from same-day to a week, tone got clipped" — using
your own words rather than quoting the email verbatim (this is the user's
private mail, but paraphrasing is still the more useful summary format).

### 3. Present results

Give the user:

1. A quick summary count (e.g. "14 threads: 6 positive, 3 negative, 4
   neutral, 1 mixed").
2. A table or list of threads with subject, participants, date span,
   sentiment, and a one-line reason.
3. Call out the negative/mixed ones specifically, since those are usually
   what the user actually cares about — flag any that look like they need a
   follow-up.

Keep the per-thread reasoning tight (one line) unless the user asks to dig
into a specific thread, in which case walk through that one exchange in more
detail.

## Notes

- This only reads mail (`gmail.readonly` scope) — it never sends, deletes, or
  modifies anything.
- If the user has a very large mailbox, encourage a `--query` filter (e.g.
  `from:someone@example.com`) rather than scanning everything — it's faster
  and the results are more useful when scoped to a specific relationship or
  topic.
- Body text is truncated to ~3000 characters per message to keep things
  manageable; this is almost always enough to judge tone.
