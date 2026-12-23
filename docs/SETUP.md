# Gmail Sentiment Analysis: Setup Guide

This tool reads your Gmail messages from a date range you choose, saves them to a file on your computer, and lets Claude (an AI assistant) tell you which conversations were positive, negative, neutral, or tense.

**You do not need to know how to code.** If you can install a program and copy-paste commands, you can do this. Set aside about 20 to 30 minutes for the first time. After that, each use takes about a minute.

---

## How it works (the 30-second version)

1. **Google gives you a "permission slip"** (a file called `credentials.json`) that lets this tool ask to read your email. You create this yourself, once, for free.
2. **You sign in and click Allow** one time. The tool saves a key (`token.json`) so you don't have to sign in again.
3. **The tool downloads your emails** into a file called `emails.json` on your own computer.
4. **You give `emails.json` to Claude**, and Claude analyzes the tone of each conversation.

The tool only has **read-only** access. It cannot send, delete, or change anything in your Gmail.

---

## Privacy and safety: read this first

- Your emails are saved to `emails.json` on **your computer only**. Nothing is uploaded anywhere until *you* give that file to Claude.
- When you give `emails.json` to Claude, the email content in it is shared with Claude for analysis. Use a narrow date range or a search filter if you only want specific conversations analyzed.
- **Never share these three files with anyone, and never upload them to GitHub or any website:**
  - `credentials.json`
  - `token.json` (anyone who has it can read your email)
  - `emails.json` (it contains your actual emails)
- To cut off access at any time, go to <https://myaccount.google.com/connections>, find the app you created, and click **Remove access**.

---

## What you need

- A computer (Windows, Mac, or Linux)
- A Gmail account
- **Python 3.9 or newer.** Check by opening a terminal (see below) and typing `python --version`. If you get an error or a number below 3.9, download Python from <https://www.python.org/downloads/>. On Windows, tick **"Add Python to PATH"** during installation.
- A Claude account (free is fine to start) at <https://claude.ai>

> **What's a terminal?**
> - **Windows:** press the Windows key, type `cmd`, press Enter.
> - **Mac:** press Cmd+Space, type `Terminal`, press Enter.
>
> It's a window where you type commands. You will copy and paste each command below, then press Enter.
>
> On some computers, the command is `python3` instead of `python` (and `pip3` instead of `pip`). If one doesn't work, try the other.

---

## Step 1: Download this project

**Easiest way:** on this GitHub page, click the green **Code** button, then **Download ZIP**. Unzip it somewhere easy to find, such as your Documents folder.

**Then open your terminal inside that folder:**

```
cd path/to/the/unzipped/folder
```

Tip: type `cd ` (with a space), then drag the folder into the terminal window and press Enter.

---

## Step 2: Install the required software

Copy and paste this into the terminal:

```
pip install -r requirements.txt
```

Wait for it to finish. Lots of text scrolling by is normal.

---

## Step 3: Create your Google permission slip (`credentials.json`)

This is the longest step, but you only do it once. Google requires every app that reads Gmail to be registered, so you are registering your own private copy of this tool.

### 3a. Create a Google Cloud project

1. Go to <https://console.cloud.google.com/> and sign in with the Gmail account you want to analyze.
2. If asked to agree to terms, accept them.
3. At the top of the page, click the project dropdown (next to the "Google Cloud" logo), then click **New Project**.
4. Name it something like `email-sentiment`. Leave everything else as is and click **Create**.
5. Make sure the new project is selected in the dropdown at the top.

### 3b. Turn on the Gmail API

1. Go to <https://console.cloud.google.com/apis/library/gmail.googleapis.com>
2. Make sure your new project is selected at the top.
3. Click **Enable**.

### 3c. Set up the consent screen

This is the screen you'll see when you click Allow later.

1. Go to <https://console.cloud.google.com/auth/overview> (or search for "OAuth consent screen" in the search bar at the top).
2. If you see a **Get started** button, click it. Fill in:
   - **App name:** `email sentiment` (anything is fine)
   - **User support email:** choose your email
   - **Audience:** choose **External**
   - **Contact email:** your email
   - Tick the agreement box and click **Create**.
3. In the left menu, click **Audience**.
4. Under **Test users**, click **Add users**, enter **your own Gmail address**, and click **Save**.

> **Do not skip adding yourself as a test user.** If you do, Google will block you later with an "access denied" error.

You do **not** need to publish the app or submit it for verification. It stays in "Testing" mode, which is fine for personal use.

### 3d. Create and download the credentials file

1. In the left menu, click **Clients** (or go to <https://console.cloud.google.com/auth/clients>).
2. Click **Create client**.
3. For **Application type**, choose **Desktop app**.
4. Name it anything (for example `desktop`) and click **Create**.
5. A box appears. Click **Download JSON**.
6. Find the downloaded file (it will have a long name like `client_secret_123456-abc.json`).
7. **Rename it to exactly `credentials.json`** and move it into the project folder from Step 1, next to `fetch_emails.py` and `gmail_auth.py`.

> **Where does it go?** `credentials.json` goes in the main project folder (the one you opened in the terminal), not inside the `scripts` folder.

---

## Step 4: Sign in and allow access (one time)

In your terminal (still inside the project folder), run:

```
python scripts/gmail_auth.py
```

What happens:

1. Your web browser opens a Google sign-in page.
2. Choose your Gmail account.
3. You'll likely see **"Google hasn't verified this app."** This is expected, because you made the app yourself and it's only for you. Click **Advanced**, then **Go to email sentiment (unsafe)**.
4. Click **Continue** or **Allow** to grant read-only access to your Gmail.
5. The browser says the authentication flow is complete. Go back to the terminal. You should see: `Authorization successful. Token saved to token.json`

You now have a `token.json` file. You will not need to sign in again for a while.

> **Heads up:** while your Google app is in "Testing" mode, Google expires the sign-in after about 7 days. If you later see an error about an invalid or expired token, delete `token.json` and repeat this step.

---

## Step 5: Download your emails

Run this command, changing the dates to the range you want (format is `YYYY-MM-DD`, and both dates are included):

```
python scripts/fetch_emails.py --start 2026-06-01 --end 2026-06-30 --output emails.json
```

You should see something like: `Wrote 12 threads (15 messages) to emails.json`

### Optional filters

Add `--query` to narrow things down. It works exactly like typing into the Gmail search box.

| What you want | Add this to the command |
|---|---|
| Only emails from one person | `--query "from:name@example.com"` |
| Only emails to one person | `--query "to:name@example.com"` |
| Only emails about a topic | `--query "subject:project update"` |
| Only emails with attachments | `--query "has:attachment"` |

Example:

```
python scripts/fetch_emails.py --start 2026-06-01 --end 2026-06-30 --output emails.json --query "from:client@example.com"
```

By default the tool fetches up to 200 messages. To raise the limit, add `--max-messages 500`.

---

## Step 6: Have Claude analyze the tone

1. Go to <https://claude.ai> and start a new chat.
2. Click the attachment (paperclip or **+**) button and upload `emails.json`.
3. Type something like:

> This file contains my Gmail threads. For each conversation, tell me whether the overall tone was positive, negative, neutral, or mixed. Flag any conversations that got tense, and give a one-line reason for each.

Claude will read the file and give you a thread-by-thread breakdown.

### Prompts you can try

- "Which conversations were the most negative, and why?"
- "How has the tone of my emails with this person changed over time?"
- "Summarize the overall mood of these emails in one paragraph."

---

## Optional: install it as a Claude skill

If you'd like Claude to know how to use this tool automatically, this repo includes a `SKILL.md` file. A "skill" is a folder of instructions that Claude can load when relevant.

1. Zip the project folder, **leaving out `credentials.json`, `token.json`, and `emails.json`**.
2. In Claude, open **Settings**, find **Capabilities** (or **Skills**), and upload the zip.

Note that Claude's online chat often can't reach Gmail directly or open a sign-in window, so you will still run Steps 4 and 5 on your own computer and upload `emails.json` yourself. The skill works best in environments where Claude can run the scripts on your machine, such as Claude Code or Claude Cowork.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `python: command not found` | Try `python3` instead, or install Python (see "What you need"). |
| `pip: command not found` | Try `pip3`, or `python -m pip install -r requirements.txt`. |
| `Missing dependencies` | Run Step 2 again. |
| `Credentials file not found` | `credentials.json` must be in the folder you ran the command from. Check the spelling and that it's not `credentials.json.txt`. |
| Browser says **"Access blocked"** or **"Error 403: access_denied"** | You didn't add yourself as a test user. Go back to Step 3c and add your Gmail address. |
| Browser says **"Google hasn't verified this app"** | Normal. Click **Advanced**, then **Go to ... (unsafe)**. It's your own app. |
| `Token ... is invalid and can't be refreshed` | Delete `token.json` and run Step 4 again. |
| Gmail API has not been used in project... | Go back to Step 3b and make sure the Gmail API is enabled for the same project. |
| `Wrote 0 threads` | No emails matched. Check your dates and query. |
| The browser doesn't open during Step 4 | Copy the link shown in the terminal and paste it into your browser manually. |
| `Warning: hit --max-messages cap` | Use a shorter date range, or add `--max-messages 500`. |

---

## Cleaning up when you're done

- **Delete `emails.json`** when you no longer need it, since it holds copies of your emails.
- **Remove the app's access** at <https://myaccount.google.com/connections> if you won't use the tool again.
- You can delete the Google Cloud project at <https://console.cloud.google.com/cloud-resource-manager>.

---

## Files in this project

| File | What it is | Safe to share? |
|---|---|---|
| `scripts/gmail_auth.py` | Handles the one-time sign-in | Yes |
| `scripts/fetch_emails.py` | Downloads emails to a file | Yes |
| `requirements.txt` | List of software to install | Yes |
| `SKILL.md` | Instructions for Claude | Yes |
| `credentials.json` | **Your** Google permission slip | **No, never** |
| `token.json` | **Your** saved sign-in key | **No, never** |
| `emails.json` | **Your** downloaded emails | **No, never** |
