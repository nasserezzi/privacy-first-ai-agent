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
