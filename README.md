<div align="center">

# 🤖 Internship Alert Bot

_A personal automation bot that scrapes LinkedIn for internship listings and sends real-time Telegram alerts — built for educational purposes._

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite)
![Telegram](https://img.shields.io/badge/Telegram-26A5E4?style=flat-square&logo=telegram)
![AWS EC2](https://img.shields.io/badge/AWS_EC2-FF9900?style=flat-square&logo=amazonaws&logoColor=white)
![BeautifulSoup](https://img.shields.io/badge/BeautifulSoup4-FF6F00?style=flat-square)
![License](https://img.shields.io/badge/license-Educational%20Use%20Only-orange?style=flat-square)

_Personal project · For educational purposes only · Hosted on AWS EC2_

</div>

---

## Table of Contents

- [Motivation](#motivation)
- [What It Does](#what-it-does)
- [How It Works](#how-it-works)
- [Key Features](#key-features)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Getting Started (Local)](#getting-started-local)
- [Environment Variables](#environment-variables)
- [Run Locally](#run-locally)
- [Deployment on AWS EC2](#deployment-on-aws-ec2)
  - [Step 1 — Launch EC2 Instance](#step-1--launch-ec2-instance)
  - [Step 2 — Connect via SSH](#step-2--connect-via-ssh)
  - [Step 3 — Set Up the Server](#step-3--set-up-the-server)
  - [Step 4 — Upload Your Bot](#step-4--upload-your-bot)
  - [Step 5 — Run with screen](#step-5--run-with-screen)
  - [Step 6 — Auto-restart on Reboot](#step-6--auto-restart-on-reboot)
  - [EC2 Quick Reference](#ec2-quick-reference)
- [Engineering Decisions](#engineering-decisions)
- [Roadmap](#roadmap)
- [Disclaimer](#disclaimer)

---

## Motivation

Finding internships as a student is tedious — you have to constantly check job boards and hope you haven't missed anything. I built this bot to automate that process: it monitors LinkedIn for relevant internship postings in Sri Lanka and remote, then instantly pushes alerts to my Telegram so I never miss an opportunity.

This project was also a hands-on way to learn web scraping, task automation, working with external APIs in Python, and deploying a real application on AWS EC2.

---

## What It Does

| Problem                             | Solution                                               |
| ----------------------------------- | ------------------------------------------------------ |
| Manually checking LinkedIn daily    | Bot runs every ~1 hour automatically                   |
| Missing freshly posted internships  | Filters for jobs posted in the last 24 hours           |
| Seeing the same listings repeatedly | SQLite database deduplicates already-seen jobs         |
| Irrelevant job titles appearing     | Keyword-based relevance filter (intern, trainee, etc.) |
| No real-time notification           | Instant Telegram alert with job details and apply link |

---

## How It Works

1. The bot wakes up every 50–70 minutes (randomized to reduce detection risk).
2. It loops through a list of search keywords × locations (Sri Lanka + Remote).
3. For each combination, it hits LinkedIn's public guest jobs API and parses the results.
4. Each job is checked against an SQLite database — if it's new and relevant, a Telegram message is sent.
5. The job is then marked as seen so it won't trigger duplicate alerts.

---

## Key Features

| Feature                | Details                                                               |
| ---------------------- | --------------------------------------------------------------------- |
| **LinkedIn Scraping**  | Uses LinkedIn's public guest job search API (no login needed)         |
| **24-hour Filter**     | Only surfaces freshly posted listings (`f_TPR=r86400`)                |
| **Deduplication**      | SQLite tracks seen job IDs to avoid repeat alerts                     |
| **Relevance Filter**   | Rejects listings that don't contain intern-related keywords           |
| **Telegram Alerts**    | Formatted HTML messages with title, company, location, and apply link |
| **Rate Limit Safety**  | Randomized delays between requests to stay polite to servers          |
| **Persistent Logging** | Logs to both console and `bot.log` file                               |
| **Env-based Config**   | Secrets loaded from `.env` — never hardcoded                          |

---

## Tech Stack

| Layer             | Technology                   |
| ----------------- | ---------------------------- |
| **Language**      | Python 3.10+                 |
| **Scraping**      | `requests`, `BeautifulSoup4` |
| **Storage**       | SQLite (`sqlite3`)           |
| **Notifications** | Telegram Bot API             |
| **Config**        | `python-dotenv`              |
| **Logging**       | Python `logging` module      |
| **Hosting**       | AWS EC2 t2.micro (free tier) |

---

## Project Structure

```
internship-alert-bot/
├── bot.py          # Main script — scraper, filter, scheduler
├── seen_jobs.db    # Auto-created SQLite database (gitignore this)
├── bot.log         # Auto-created log file (gitignore this)
├── .env            # Your secrets (gitignore this)
└── README.md
```

---

## Getting Started (Local)

**Prerequisites:** Python 3.10+, a Telegram bot token, and a Telegram chat ID.

```bash
git clone https://github.com/your-username/internship-alert-bot.git
cd internship-alert-bot
pip install requests beautifulsoup4 python-dotenv
```

**Setting up a Telegram Bot:**

1. Message [@BotFather](https://t.me/botfather) on Telegram and create a new bot.
2. Copy the bot token it gives you.
3. Start a chat with your bot, then visit `https://api.telegram.org/bot<YOUR_TOKEN>/getUpdates` to find your chat ID.

---

## Environment Variables

Create a `.env` file in the project root:

```env
TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here
TELEGRAM_CHAT_ID=your_telegram_chat_id_here
```

> **Never commit your `.env` file.** Add it to `.gitignore`.

---

## Run Locally

```bash
python bot.py
```

On first run, the bot will initialize the SQLite database, send a startup message to your Telegram, and begin the first job check immediately. Logs are written to both `bot.log` and the terminal. Use `Ctrl+C` to stop it.

---

## Deployment on AWS EC2

The bot is hosted on an **AWS EC2 t2.micro** instance (free tier). This is the right approach for this bot since it runs as a persistent `while True` loop — EC2 handles this natively, running 24/7 without any execution time limits.

> **Free tier:** AWS gives you 750 hours/month of t2.micro, which is enough to run continuously for 12 months at zero cost. After 12 months it's approximately $8–10/month. Set a billing alert under _AWS Console → Billing → Budgets_ to avoid surprises.

---

### Step 1 — Launch EC2 Instance

1. Go to [console.aws.amazon.com](https://console.aws.amazon.com) → search **EC2** → click **Launch Instance**
2. Configure the instance:
   - **Name**: `internship-bot`
   - **AMI**: Ubuntu Server 24.04 LTS _(free tier eligible)_
   - **Instance type**: `t2.micro` _(free tier)_
   - **Key pair**: Click _Create new key pair_ → name it `bot-key` → type RSA → format `.pem` → download it and store it safely
   - **Security group**: Allow SSH (port 22) from _My IP_ only
3. Click **Launch instance** and wait for the status to show _Running_

---

### Step 2 — Connect via SSH

Find your instance's **Public IPv4** in the EC2 console, then from your local terminal:

```bash
# Move the downloaded key and fix permissions (required by SSH)
mv ~/Downloads/bot-key.pem ~/.ssh/
chmod 400 ~/.ssh/bot-key.pem

# Connect — replace YOUR_IP with your instance's public IPv4
ssh -i ~/.ssh/bot-key.pem ubuntu@YOUR_IP
```

---

### Step 3 — Set Up the Server

Once inside the EC2 terminal, install everything the bot needs:

```bash
# Update system packages
sudo apt update && sudo apt upgrade -y

# Install Python, pip, venv, and screen
sudo apt install python3-pip python3-venv git screen -y

# Create a directory for the bot
mkdir ~/internship-bot && cd ~/internship-bot

# Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate

# Install Python dependencies
pip install requests beautifulsoup4 python-dotenv
```

---

### Step 4 — Upload Your Bot

From your **local machine** (open a new terminal, not your SSH session):

```bash
# Upload bot.py to the server
scp -i ~/.ssh/bot-key.pem bot.py ubuntu@YOUR_IP:~/internship-bot/
```

Back in your **SSH session**, create the `.env` file with your credentials:

```bash
cd ~/internship-bot
nano .env
```

Paste the following and fill in your values:

```
TELEGRAM_BOT_TOKEN=your_token_here
TELEGRAM_CHAT_ID=your_chat_id_here
```

Save with `Ctrl+O` → `Enter` → `Ctrl+X`.

---

### Step 5 — Run with screen

`screen` keeps your bot alive even after you close the SSH terminal. Without it, the process dies the moment you disconnect.

```bash
# Start a named screen session
screen -S internship-bot

# Activate the venv and start the bot
source ~/internship-bot/venv/bin/activate
cd ~/internship-bot
python3 bot.py
```

You should see the bot start and receive a Telegram startup message. Now detach from screen **without stopping the bot**:

```
Press: Ctrl + A, then D
```

Your bot is now running in the background. You can safely close your terminal.

**Useful screen commands:**

```bash
# Re-attach to see live output
screen -r internship-bot

# Detach again without stopping
# Ctrl + A, then D

# List all active sessions
screen -ls
```

---

### Step 6 — Auto-restart on Reboot

If your EC2 instance ever reboots, you want the bot to come back up automatically. Set it up as a systemd service:

```bash
sudo nano /etc/systemd/system/internship-bot.service
```

Paste the following:

```ini
[Unit]
Description=Internship Alert Bot
After=network.target

[Service]
User=ubuntu
WorkingDirectory=/home/ubuntu/internship-bot
ExecStart=/home/ubuntu/internship-bot/venv/bin/python3 bot.py
Restart=always
RestartSec=10
EnvironmentFile=/home/ubuntu/internship-bot/.env

[Install]
WantedBy=multi-user.target
```

Save and enable the service:

```bash
sudo systemctl daemon-reload
sudo systemctl enable internship-bot
sudo systemctl start internship-bot

# Verify it's running
sudo systemctl status internship-bot
```

The bot will now auto-start on every reboot without any manual steps.

---

### EC2 Quick Reference

| Task                     | Command                                                             |
| ------------------------ | ------------------------------------------------------------------- |
| SSH into server          | `ssh -i ~/.ssh/bot-key.pem ubuntu@YOUR_IP`                          |
| Upload updated script    | `scp -i ~/.ssh/bot-key.pem bot.py ubuntu@YOUR_IP:~/internship-bot/` |
| View live logs           | `sudo journalctl -u internship-bot -f`                              |
| Restart the bot          | `sudo systemctl restart internship-bot`                             |
| Stop the bot             | `sudo systemctl stop internship-bot`                                |
| Check status             | `sudo systemctl status internship-bot`                              |
| Re-attach screen session | `screen -r internship-bot`                                          |

---

## Engineering Decisions

| Decision                             | Rationale                                                                                                               |
| ------------------------------------ | ----------------------------------------------------------------------------------------------------------------------- |
| **LinkedIn guest API**               | Avoids needing login credentials or dealing with auth flows                                                             |
| **SQLite for deduplication**         | Lightweight, zero-config, and persists across restarts                                                                  |
| **Randomized sleep intervals**       | Mimics human browsing patterns to reduce rate-limit risk                                                                |
| **Relevance keyword filter**         | Many job titles don't include "intern" explicitly — filter catches variants like "trainee" and "graduate"               |
| **`python-dotenv`**                  | Keeps secrets out of source code cleanly                                                                                |
| **EC2 over Lambda**                  | Bot uses a persistent `while True` loop — Lambda's 15-minute execution limit makes it unsuitable without a full rewrite |
| **systemd over screen (production)** | systemd auto-restarts on crashes and reboots; screen is useful for interactive debugging sessions                       |

---

## Roadmap

- [ ] Add support for additional job boards (e.g., Indeed, Glassdoor)
- [ ] Daily summary digest instead of per-job alerts
- [ ] Configurable keyword list via a config file or CLI
- [ ] Docker container for cleaner EC2 deployment
- [ ] Filter by company size or industry

---

## Disclaimer

> ⚠️ **This project is for educational purposes only.**
>
> Web scraping may be subject to a platform's Terms of Service. This bot accesses LinkedIn's publicly available guest job search endpoint and does not use any authenticated sessions or bypass access controls. Use responsibly. The author is not liable for any misuse or account restrictions that may result from running this script.

---

**Author:** Built as a personal automation and learning project to practice Python scripting, API integration, task scheduling, and cloud deployment on AWS EC2.
