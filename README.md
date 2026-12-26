# 🛡️ Privacy-First Local AI Outreach & Intelligence Agent

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?style=flat-square&logo=python)
![Local LLM](https://img.shields.io/badge/Local%20LLM-Ollama%20%7C%20Qwen2.5--14B-purple?style=flat-square)
![Automation](https://img.shields.io/badge/Automation-Playwright-green?style=flat-square)
![Security](https://img.shields.io/badge/Architecture-Zero--Cloud%20%7C%20Human--in--the--Loop-red?style=flat-square)

A privacy-focused, end-to-end local AI agent designed to discover public business directories, evaluate organizational relevance using **100% local LLM inference**, and generate tailored outreach drafts via **encrypted IMAP/SSL**—with strict **Human-in-the-Loop (HITL)** governance.

---

## 🎯 Architectural Philosophy: Why Build It This Way?

Most AI automation workflows blindly send personal profiles, CVs, and organizational data to third-party cloud APIs—and worse, trigger unsupervised automated emails.

This project applies **Security-by-Design** principles to everyday workflow automation:
- **Zero-Cloud Data Processing:** All semantic filtering and drafting happen locally via `Ollama (qwen2.5:14b)`, preventing external data leakage.
- **Human-in-the-Loop (HITL) Risk Control:** The agent **never auto-sends emails**. It saves encrypted drafts to Gmail so a human reviews, approves, and schedules every message manually.
- **Zero Hardcoded Secrets:** Credentials and paths are isolated in local environment variables (`.env`) and excluded via `.gitignore`.

---

## 🏗️ System Architecture & Trust Boundaries

```mermaid
flowchart LR
    subgraph External["External Public Zone"]
        A["Public Directory & Company Websites"]
    end

    subgraph Local["Local Trust Boundary (Zero-Cloud)"]
        B["Playwright Collector<br/>(Rate-Limited)"] --> C["BS4 & Regex Parser"]
        C --> D["Local Ollama LLM<br/>(qwen2.5:14b)"]
        D -->|Relevant Mid/Large Org| E["MIME Draft Builder"]
        D -->|Low Fit / Small Shop| F["Skip & Discard"]
        E --> G[("Local CSV State<br/>(Deduplication)")]
    end

    subgraph Mail["Encrypted Channel (TLS/SSL)"]
        H["Gmail Drafts Folder<br/>(IMAP over SSL)"]
        I["Human Review &<br/>Manual Dispatch"]
    end

    A --> B
    E -->|App Password + SSL| H
    H --> I
```

---

## 🔒 Security & Privacy Controls Matrix

| Threat / Risk | Architectural Control Implemented |
| :--- | :--- |
| **Credential Exposure** | Strict `.env` configuration with `python-dotenv` + `.gitignore` rules (zero hardcoded secrets). |
| **Third-Party Data Leakage** | 100% local inference via Ollama; no resume data or prompts leave the local machine. |
| **Unintended Spam / Reputational Harm** | Draft-only design (`IMAP APPEND`) enforces mandatory human inspection before sending. |
| **Duplicate Outreach** | Local CSV state tracking prevents reprocessing previously handled contacts. |
| **Aggressive Traffic / Abuse** | Built-in configurable rate limiting and scope restricted to publicly listed business contacts. |

---

## ⚙️ Tech Stack

- **Language:** Python 3.10+
- **Browser Automation:** Playwright
- **HTML Parsing & Extraction:** BeautifulSoup4, Regex (`mailto:` & public contact endpoints)
- **Local AI Engine:** Ollama (`qwen2.5:14b`) with structured JSON output
- **Mail Transport:** `imaplib` (IMAP over SSL/TLS) + `email.mime`
- **Secret Management:** `python-dotenv`

---

## 🚀 Quick Start

### 1. Prerequisites
- Python 3.10+
- [Ollama](https://ollama.com/) installed locally with the model pulled:
  ```bash
  ollama pull qwen2.5:14b
  ```
- A Gmail account with **2-Step Verification** enabled and a dedicated **16-character App Password**.

### 2. Installation
```bash
git clone [https://github.com/nasserezzi/privacy-first-ai-agent.git](https://github.com/nasserezzi/privacy-first-ai-agent.git)
cd privacy-first-ai-agent
pip install -r requirements.txt
playwright install chromium
```

### 3. Configuration
Copy the example environment file and fill in your local credentials (never commit `.env`):
```bash
cp .env.example .env
```

### 4. Run the Agent
```bash
python agent.py
```
Approved drafts will appear in your **Gmail Drafts** folder with your attachment ready for manual review.

---

## ⚖️ Responsible Use & Compliance

This project is built strictly for **educational and personal productivity purposes**:
- Designed to process **publicly listed corporate contact information** only.
- Enforces **Human-in-the-Loop** verification; automated bulk emailing is intentionally excluded by architecture.
- Users are solely responsible for respecting website Terms of Service, rate limits, and applicable data protection regulations (such as Saudi **PDPL**).

---

## 👤 Author

**Nasser Ezzi**  
B.S. Candidate in Information Technology (Cybersecurity Track) — Saudi Electronic University  
Focus Areas: Security Architecture, Infrastructure Security, Local AI Privacy & Automation
