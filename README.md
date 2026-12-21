# 🎯 Career Hub

A self-running job and freelance radar: one web app with two separate sides, **Career** and **Freelance**. It runs on its own and needs no upkeep.

| Side | What you get | Refreshed |
|---|---|---|
| **Jobs → For you / New / All** | Vacancies read straight from companies' **own careers sites**, in 4 groups. **FAANG+:** Amazon, Apple, Microsoft. **Big tech:** NVIDIA, Salesforce, Adobe, Intel, Oracle, Databricks, MongoDB… **Finance & payments:** JPMorgan Chase, Mastercard, Citi, Morgan Stanley, Deutsche Bank, PayPal, Fidelity. **India majors:** Meesho, CRED, Sarvam AI. Some sites forbid automated reading in their robots.txt (checked every run, by the standard): Google (search pages), Meta, Netflix, Goldman Sachs, Visa, Bosch, ServiceNow, Freshworks, Qualcomm… These get an official search link instead. **Add any company yourself** (name or careers-page link). Each job gets: **role type**, **level / fresher fit**, **eligibility** (PhD-only, Master's-only and other-batch roles are hidden, with the reason), a **"how sure it's real" %**, **match % per resume**, **which resume to send**, **what to put in it**, and a **"for you" score** learned from your 👍 / 👎 / Save / Applied, plus **More like this**. The best new matches also get a cover note and form answers, ready to check. | 4× a day (sites rotate) |
| **Career** | Fresher / entry-level jobs from your target companies' careers pages, your **LinkedIn, Naukri, Internshala, Wellfound, Indeed…** job-alert emails, remote boards, the monthly HN "Who is hiring?" thread (remote, open to India), the job boards of remote-first global companies (GitLab, Canonical, Elastic, MongoDB, Datadog, Supabase, Zapier; edit `REMOTE_COMPANIES` in `config.py`) and public job pages. An **International only** filter shows jobs at companies abroad. Every job has a scam check, a "how to apply" guide, resume keywords and a referral contact. Plus an applications board, a company outreach list (graded work emails) and one-click filtered searches on every job site. | 4× a day (companies Mon + Thu) |
| **Freelance** | **Projects:** automation and AI work posted on the hiring boards of n8n, Make, Activepieces, Streamlit and Bubble (robots.txt checked every run), Hacker News posts and companies' own contract roles. Website-building jobs, bidding sites and people advertising themselves are left out. **GitHub issues:** paid ones only from real, active projects with a named amount; unpaid ones from well-known projects, clearly marked. Each has a brief to paste into Claude. Follow-ups after 3 days, and payments. Nothing is sent for you. | 4× a day |
| **Morning email** | 3 jobs to apply to, the best new gigs, 2 startups to email, 1 AI platform | daily ~08:15 IST |

**Settings** (in the app): main sectors, other sectors, locations, target roles and gig types. Experience is fixed to fresher / entry-level.
**Safety:** every post gets a verdict (verified source / likely real / unverified). Risky posts are blocked, and the Safety tab shows the reason.
**LinkedIn:** never scraped (that breaks LinkedIn's terms and gets accounts banned). Career Hub reads your own LinkedIn job-alert emails, finds public LinkedIn job pages via web search, and gives one-click entry-level LinkedIn searches.

Free tiers only: GitHub Actions (free for public repos; a private copy uses about 1,000–1,300 of the 2,000 free min/month), Render's free web plan for the app (password-protected), a private Hugging Face dataset for data, Gemini's free API, and optional free keys. Your data (contacts, tracker, settings) lives only in the **private** HF dataset.

---

## One-time setup (~15 minutes)

**1 · Hugging Face:** sign up at huggingface.co. Go to Settings → Access Tokens → **Create new token**, pick type **Write**, and copy it.

**2 · Gmail app password** (for the morning email *and* reading your job-alert emails): Google Account → Security → turn on 2-Step Verification → **App passwords** → create one. If Gmail asks, make sure IMAP is on: Gmail Settings → Forwarding and POP/IMAP.

**3 · Job alerts:** on LinkedIn, Naukri and Internshala (and Wellfound or Indeed if you use them), create job alerts for your roles and cities. Pick *Entry level / Internship* and *daily email*, sent to that same Gmail. The app's **Job sites** tab has the exact steps per site.

**4 · GitHub secrets:** in this repo, go to Settings → Secrets and variables → Actions → **New repository secret**.

| Secret | Needed? | Where |
|---|---|---|
| `HF_TOKEN` | **yes** | step 1 |
| `GEMINI_API_KEY` | **yes** | aistudio.google.com → Get API key |
| `GMAIL_ADDRESS` + `GMAIL_APP_PASSWORD` | **yes** for alerts + email | step 2 |
| `GROQ_API_KEY` | recommended | console.groq.com (backup AI) |
| `TOMBA_KEY` + `TOMBA_SECRET`, `HUNTER_API_KEY`, `ZEROBOUNCE_API_KEY` | recommended | email finders / verifiers (free plans) |
| `SERPER_API_KEY`, `TAVILY_API_KEY`, `JINA_API_KEY` | optional | better search / backup search / JS sites |

**5 · Start the collectors:** in the **Actions** tab, click **Run workflow** on **Deploy app** (makes the private data store), then **Gig + job radar**, then **Job finder**.

**6 · The app on Render (free):** sign in at render.com with GitHub → **New → Blueprint** → pick this repo. Render reads `render.yaml` and asks for two values: `HF_TOKEN` (same as step 1) and `APP_PASSWORD` (your own login password, 10+ characters). Press **Apply**. Render gives you a link like `https://career-hub-xxxx.onrender.com`.

**7 · Link the morning email to it:** GitHub → Settings → Secrets and variables → Actions → **Variables** → New variable `APP_URL` = your Render link. Bookmark the link on your phone.

From then on it runs, refreshes and redeploys by itself.

## Entry-level focus, instant alerts, Apply with Claude (Dec 2026)

- **Last 60 days only.** Big companies and Startups & more show only roles posted (or first seen) in the last 60 days (`MAX_JOB_AGE_DAYS`).
- **Entry-level by default.** Big companies shows "Fits a fresher" and "Level not stated". "Stretch (1–3 yrs)" is off unless you tick it. Job-board searches always add intern / new grad / junior / entry level / fresher.
- **Instant email** (`careers/alerts.py`). After every run, each NEW role that is all of the following is emailed to you once:
  - entry-level
  - eligible for you
  - recent
  - a 60%+ match with one of your resumes
- **Dead boards parked.** A job board found by search that answers "not found" (or is a huge aggregator) is set aside for 30 days, so it stops using a read slot every run.
- **Apply with Claude.** This button on a job adds it to the apply queue (Applications tab). Fill in "Your application answers" once. Then ask Claude "apply to my Career Hub queue". Claude, through the Chrome extension, fills each form from those answers and the named resume. It stops before submitting, and **you review and press Submit**. It never types passwords and leaves personal questions (gender, disability, etc.) to you.

## Newest first and a wider search (17 Dec 2026)

- **Newest first** is the default in Big companies and Startups & more. A **🆕 New in the last 48 hours** section sits on top of Big companies (found in the last 48 h, and posted in the last 7 days when the site gives a date).
- **LinkedIn, the allowed way.** LinkedIn's own site can't be read automatically (its terms and robots.txt forbid it). Career Hub widens through:
  - your **LinkedIn / Naukri / Internshala job-alert emails**, now read from all of Gmail for the last 7 days, not just the inbox;
  - **public LinkedIn job pages found by web search**: 40 searches a run instead of 16, using "entry level" and "internship" as well as "fresher".
- **24 more large employers on Workday** with India tech / R&D centres, each checked before adding: Novartis, AstraZeneca, Amgen, GSK, Sanofi, MSD, J&J, Pfizer, Medtronic, Abbott, Thermo Fisher, Danaher, IQVIA, GE HealthCare, Philips, Roche, KLA, Target, S&P Global, Gartner, Caterpillar, Shell, Wells Fargo, BlackRock, State Street. 12 Workday sites are read per run (was 6).
- **Startup job boards:** 40 searches a run (was 24), and 60 found boards read per run (was 25).

## International, Indian companies and researched startups (11 Dec 2026)

- **Jobs abroad** (Europe, Asia, Australia / NZ, Middle East): each one gets a tag from its own text: **sponsors visa**, **relocation help** or **visa not stated**. Roles that say they can't sponsor, or that need existing work rights there, are hidden. Only Daksh's profile sees jobs abroad (`ABROAD_*` in `config.py`). The Americas are left out.
- **Where filter** on Big companies: India · Remote · Abroad.
- **Email alerts abroad** only for roles that sponsor the visa or help you relocate.
- **New companies**, each checked by `careers/find.py` on GitHub's servers (robots.txt first):
  - International: 43 job boards that answered (Agoda, Wolt, HelloFresh, Celonis, Deliveroo, Woven by Toyota, Isomorphic Labs, Helsing, Wayve…) plus 15 careers links (Booking.com, Zalando, Spotify, Canva, Grab, Mercari, SAP…).
  - Amazon new-grad, intern and ML roles in 9 countries abroad.
  - Indian tech companies: 9 more boards (InMobi, Paytm, Zeta, Glance, Groww, Druva, Mindtickle, Atlan, Pocket FM), Fractal (Workday) and links (Razorpay, PhonePe, Zepto, Postman, BrowserStack…).
  - Indian IT services: fresher-hiring links (TCS, Infosys, Wipro, HCLTech, Tech Mahindra, Cognizant, Accenture, Capgemini, LTM, Persistent, Tata Elxsi, LTTS, KPIT).
  - Startups (AI / ML, bio & health AI, drones / defence / space / robotics): 12 boards + 12 links, each with a sector tag.
- **More runs.** GitHub was skipping half of the scheduled runs, so the radar is now asked every 2 hours and skips itself if the last real run was under 5 hours ago.

## Profiles: Daksh, Aruja, Lubhana

One app, three separate profiles. Each person signs in with **their own password** and gets their own:
- resumes and match % / which-resume advice
- 👍 / 👎 and "For you" learning
- applications tracker
- added companies (their jobs are shown only to whoever added the company)
- profile: field, degree, graduation year, roles and cities. These decide eligibility (e.g. PhD-only roles) and job-site links.

Nothing one person does changes what another sees. The job lists collected from public careers sites are shared. Only Daksh's profile has the Freelance side, the outreach companies and contacts, scam reports and the radar settings. Those are private to him, and the last two steer the shared collectors.

**To open Aruja's and Lubhana's profiles:**
1. In Render → career-hub → Environment, add `APP_PASSWORD_ARUJA` and `APP_PASSWORD_LUBHANA` (10+ characters each).
2. Send each person their own password.

Until a password is set, that profile can't be opened. Changing a password signs that person out everywhere.

Storage: Daksh's files stay where they were. Aruja's and Lubhana's live under `users/aruja/…` and `users/lubhana/…` in the same private dataset.

## Good to know
- **Backup timer:** GitHub's own schedule sometimes skips runs when GitHub is busy. With `GH_DISPATCH_TOKEN` set in Render (a fine-grained GitHub token for this repo only, permission *Actions: read and write*), the app starts the update itself when you open it and the data is over 7 hours old, and the Status tab gets **Update now** buttons.
- **Sleep:** on Render's free plan the app sleeps after 15 minutes unused. Opening the link wakes it in about a minute. The collectors don't depend on it.
- **Why Render, not Hugging Face Spaces:** since July 2026, Hugging Face charges for Docker/Gradio Spaces on its free plan. The data store stays on Hugging Face (free, private).
- **Login:** the Render link is public, so the app asks for `APP_PASSWORD`. It refuses to show anything if no strong password is set, and slows down guessing (5 tries per 15 minutes).
- **Change sectors, roles, cities or gig types** in the app's ⚙ Settings. **Change your skills or projects** in `config.py`; saving it redeploys automatically.
- **A broken source** shows as down in the Status tab. The others keep working, and its last results are kept.
- **Teach the scam shield:** press **Report scam** on a post (it's hidden at once), **Not a scam** on a blocked post (it comes back with a warning), or **It's senior / It's entry** on a job. The Safety tab shows what it learned. Every change is versioned. To undo, run `DATA_DIR=data python -m common.feedback rollback <version>` after `python -m common.hfstore pull`.

---

## How good is the filtering? (measured, not guessed)

The two filters were tested on **EMSCAD**, a public set of 17,880 real job ads (866 confirmed scams). The ads were split 60 % train and 40 % test. Tuning used train only. The test split was opened **once**, at the end (`eval/test_runs.log` has 1 line).

| On the test split | Before | Final | Plain meaning |
|---|---|---|---|
| Scams blocked | 8.2 % | **12.2 %** | about 1 in 8 scams caught by the text rules alone |
| Real jobs wrongly blocked | 1.0 % | **0.24 %** | about 1 in 400 |
| Senior jobs that still reach you | 27.8 % | **25.1 %** | most are "level not stated" (shown with a "check level" tag) |
| Entry jobs wrongly hidden | 16.0 % | 16.0 % | no change |

**Honest catch:** EMSCAD repeats scam campaigns. Counting only test scams whose campaign never appears in train, the text rules catch **4.9 %**. The rules are a last line of defence. Most of the safety comes from *where* a post comes from: official careers pages, DKIM-checked alert emails, known platforms, and your own reports. Full details are in [`REPORT.md`](REPORT.md) and [`eval/REDTEAM.md`](eval/REDTEAM.md).

## Big companies: how good is the sorting? (measured)

260 real jobs from the 30 careers sites were labelled by hand **before** tuning (`eval/careers/`), and 100 more were
kept apart as a blind test. The classifier is plain rules you can read (`careers/classify.py`), tuned in a logged loop
(`eval/careers/LOOP.md`): 21 tries, 11 kept, 10 rejected by the declared rule.

| On the blind test (n=100) | Before | Final | 95 % range (final) |
|---|---|---|---|
| Role family right | 61 % | **93 %** | 88–98 % |
| Level right | 93 % | **94 %** | 89–98 % |
| "Is this an ML/AI role?" right | 92 % | **98 %** | 95–100 % |
| "Non-technical?" right | 88 % | **96 %** | 92–99 % |

- **Honest catches.**
  - Big-company sites list very few fresher jobs (about 4.5 % fit a fresher, 9 % counting 1–3-year stretch roles), so the fresher numbers rest on very few cases (n=2 in test). Don't trust them yet.
  - The test set was scored 3 times: the first final run, the untuned baseline for comparison, and a final run after adding training data. All are logged in `eval/careers/test_runs.log`.
  - Team names can fool it: "Prime Video" made about 7 of 2,002 jobs look like computer vision. The fix didn't pass the accept rule, so it stays off.
- **"How sure it's real".** This is a rule score, not a measured probability. A job that comes from the company's own careers system, at that company's own web address, gets 95–99 %. A look-alike address or scam words drop it below 55 %, and then it's hidden.
- **Resume match.** It is the share of the job's skills that your resume shows: title ×3, required ×2, other ×1. If the post names fewer than 3 skills, no % is shown. No AI writes the advice, so text inside a job post can't steer it. Resumes are kept as text only, in your private data store.

## Big companies: eligibility and learning (measured)

**Eligibility** (`careers/eligible.py`). It is tested on 50 real job posts that mention PhD, Master's or graduation years. They were hand-labelled before the rules were written and are hash-locked in `eval/careers/eligibility.jsonl`.
- **Result:** 50 / 50 right. All 12 jobs a 2027 B.Tech can't apply to were hidden, and none of the 38 open ones were.
- **Catch:** n is small, so the 95 % range for "open jobs wrongly hidden" is 0–8 %. The posts were also scored after the rules had been fixed twice on these same cases (the heading bug and the "degree in" bug). The fixes were general, but this is not a blind test.
- **Profile:** your degree and graduation year live in `config.py` (`degree`, `grad_year`).

**For-you learning** (`careers/learn.py`). This is plain counting: how much more often a feature appears in jobs you liked than in jobs overall. Every score lists its reasons.
- **Simulated test** (`eval/careers/learn_sim.py`). Simulated users with a hidden taste react to N real jobs, and the learner ranks the *other* jobs. On the AUC scale, 1.0 means a perfect ranking and 0.5 means random.

| After | GenAI/CV fresher taste | Hardware taste | Data roles taste |
|---|---|---|---|
| 5 reactions | 0.85 (0.72–0.92) | 0.94 | 0.94 |
| 10 reactions | 0.91 (0.86–0.95) | 0.96 | 0.97 |
| 40 reactions | 0.95 (0.92–0.98) | 0.98 | 0.98 |

- **Break test.** With 20 % mistaken clicks, the average after 10 reactions was 0.82, but the worst split was 0.44, worse than random. So "For you" only becomes the default order after **10 reactions**. Every reaction can be undone, and "Forget everything" resets it.
- **Honest limit.** The simulated tastes are clean rules over the same features the learner sees, so real use will be noisier. After 10 real reactions, the app shows a self-check on your own reactions (leave one out: where would it have ranked that job?).

## For developers

| Command | What it does | Time |
|---|---|---|
| `bash tests/run_all.sh` | every test: gates, feedback learning, both radars, deploy, 53 attack tests | ~1 min |
| `bash eval/fetch_emscad.sh` | download EMSCAD (pinned SHA-256) to `eval/.data/` | ~10 s |
| `python -m eval.run_eval` | metrics on **train**, with 95 % ranges, change vs baseline and calibration | ~30 s |
| `python -m eval.loop` | the improvement loop (train only, resumable, logged in `eval/LOOP.md`) | ~6 min |
| `python -m eval.run_eval --final` | the **test** split, logged. Already run once; don't re-run to tune. | ~30 s |

Layout: `config.py` (every setting, checked at start: unknown keys are an error) · `common/` (scam shield `trust.py`, fresher filter `levels.py`, output gates `gates.py`, feedback learning `feedback.py`) · `gigs/`, `roles/`, `jobs/` (the three collectors) · `app/` (FastAPI + one-page UI) · `eval/` (harness, loop, objective, red-team report) · `tests/`.
