# Claude-Skill-Gmail-Sentiment-Analysis

Claude-Skill-Gmail-Sentiment-Analysis is built with Python and the Gmail API. It downloads the email threads from a date range you choose. Claude then reads each conversation and judges whether the tone was positive or negative. The tool has read-only access and keeps your emails on your own computer. It also flags tense conversations that may need a follow-up.

## What it does

The skill is made of two small Python scripts that work together with Claude. The first script signs you in to your Google account once and saves a read-only access token on your computer. The second script uses that token to download every email in a date range you choose. You can narrow the results with any search operator that Gmail itself understands, such as `from:client@example.com` or `subject:invoice`. The emails are grouped into threads and sorted by time, then written to a single JSON file called `emails.json`.

Claude then reads that file and goes through each thread from the first message to the last. It labels every thread as positive, negative, neutral, or mixed, and it gives a one-line reason for each label. Threads that start out friendly and turn tense are marked as mixed so that the shift is not lost. The negative and mixed threads are called out at the end because those are usually the ones that need a follow-up.

The tool has read-only access, so it can never send, delete, or change anything in your mailbox. Your emails stay in a file on your own computer until you choose to give that file to Claude.

## Project structure

```
docs/
├── SKILL.md            # instructions that tell Claude how to run the skill
├── SETUP.md            # step-by-step setup guide for first-time users
├── README.md           # this file
├── LICENSE             # MIT license
├── .gitignore          # keeps private credential files out of git
├── requirements.txt    # Python packages needed by the scripts
└── scripts/
    ├── gmail_auth.py   # one-time sign-in that saves token.json
    └── fetch_emails.py # downloads emails into emails.json
```

## Getting started

### Prerequisites

* Python 3.9 or newer
* A Gmail account
* A Google Cloud project with an OAuth "Desktop app" client, which the setup guide walks you through creating
* A Claude account

### Installing it

```
git clone https://github.com/haroonriaz116/GmailSentimentAnalysisClaudeSkill.git
cd GmailSentimentAnalysisClaudeSkill
pip install -r requirements.txt
```

Next, follow Step 3 of [SETUP.md](SETUP.md) to create your own `credentials.json` file and place it in the project folder. Every user needs a personal copy of this file, because it is tied to the Google Cloud project that you create.

### Running it

```
python scripts/gmail_auth.py
python scripts/fetch_emails.py --start 2026-06-01 --end 2026-06-30 --output emails.json
python scripts/fetch_emails.py --start 2026-06-01 --end 2026-06-30 --output emails.json --query "from:client@example.com"
```

The first command opens your browser so that you can sign in and allow read-only access. You only need to run it once. The second command downloads every email in the date range. The third command does the same but keeps only the emails that match your Gmail search.

After the download finishes, upload `emails.json` to Claude and ask for a tone analysis. You can also install the whole folder as a Claude skill, in which case Claude runs these steps for you in an environment that has network access, such as Claude Code.

## Design notes

The scripts only fetch and organize the emails, and they make no attempt to score the tone themselves. Tone in email often lives in subtext, such as a polite message that has turned cold or a reply that has become shorter over time, and a keyword counter would miss that. For this reason the judgment is left to Claude, which reads each thread in full.

Each message body is cut off after about 3000 characters so that the output stays manageable, and this is almost always enough to judge the tone. When an email has no plain-text version, the script strips the HTML tags and uses the remaining text instead. The download stops at 200 messages by default, and the output file says `"truncated": true` whenever that limit was reached so that nothing is silently left out.

While a Google Cloud app is in Testing mode, Google expires the saved sign-in after about seven days. When that happens, the scripts print a clear message and the sign-in script offers a fresh browser login instead of crashing.

## Privacy

The files `credentials.json`, `token.json`, and `emails.json` must never be shared or committed to git. The first two give access to your Google account and the third contains your actual emails. All three are listed in `.gitignore` for this reason.

## Contact

Haroon Riaz — haroonriaz116@gmail.com
