# FinPath AI

A local dashboard for Indian banking questions, bank-specific process guides and saved conversations. The interface, artwork, search index and reviewed content ship with the application.

## Run

On Windows, double-click **Start FinPath.cmd** with Python 3.10 or newer installed. It opens the dashboard in your browser. Keep the launcher window open while using the app.

From this directory on any platform:

```sh
python app.py --open
```

The default address is [Open FinPath](http://127.0.0.1:8765). Use `--port 9000` to choose another local port. With `--open`, the launcher can choose a free port if the requested one is occupied. No package installation or model download is required.

## Workspace

- **Dashboard** opens the assistant, directory, topic collections and your recent chats.
- **Bank directory** lists 1,948 institutions. Search by name, former name or city, filter by institution type and listed state or union territory, and open a profile to inspect its sources. State filters describe recorded locations. Nationwide branch networks require the bank’s own locator.
- **Process library** covers accounts and KYC, deposits and savings, payments, cards and digital banking, loans, service issues, NRI and forex, and business banking. Bank-specific coverage varies by product.
- **AI assistant** accepts a bank in the question or the bank selector. Follow-up questions use the current conversation. The source chips open the underlying official material.
- **Chat history** lets you search and reopen saved threads. Conversation settings let you rename, archive or restore a chat. Export a conversation as JSON from its chat header. Ctrl/Cmd K searches banks, guides and chats together.

## Knowledge and answers

The November 24, 2026 edition contains curated summaries of bank documents and official guidance. Bank names and classifications were checked against the RBI bank directory. Each guide includes its own source. Pricing and terms can change after review. For deposit rate questions the assistant links to the issuer so the user can select the right tenure, customer type and effective date.

The directory includes all 28 regional rural banks in the government list and both local area banks. It also contains 34 state cooperative banks, 351 district central cooperative banks and 1,439 other cooperative banks. Each regional rural profile records its head office, sponsor and at least two institution-specific guides. Across all bank types, 99 institutions have individual product or service guides. Other profiles provide official directory evidence and links to applicable general guidance. Individual branch availability, licence changes and current prices require separate verification.

Directory sources include the [regional rural bank list](https://financialservices.gov.in/list-rrbs-functioning-country), [RBI bank links](https://www.rbi.org.in/scripts/banklinks.aspx), [NABARD supervised entities](https://www.nabard.org/pdf/List-of-Entities-supervised-by-NABARD.pdf) and [DICGC insured banks](https://www.dicgc.org.in/insured-banks). Known predecessor names route to the successor bank. Similar names in different towns are distinguished by location.

`data/banks.json` contains the initial institution profiles. `data/directory.json` contains registry links and regional, local, national and international institution records. `data/cooperatives.json` contains cooperative profiles. `data/processes.json` contains wider process guides and worked bank examples. The local relevance index rebuilds in memory on startup. To update coverage, edit the records, review the linked sources, update the review date in `rag_pipeline.py` and restart. Earlier unsourced text files are retained for reference and excluded from retrieval.

Library answers work offline. To enable synthesis through Groq, configure `GROQ_API_KEY` in a local `.env` file or environment variable. `LLM_MODEL`, `LLM_TEMPERATURE` and `LLM_MAX_TOKENS` are optional. When enabled, Groq receives the question, matching evidence and up to five previous exchanges from that chat. If the service is unavailable, FinPath returns a labelled library answer. Set `FINPATH_OFFLINE=1` in the process environment to force local answering.

## Conversation storage

SQLite stores completed questions and answers and source snapshots in `var/workspace.sqlite3`. The persistent, HTTP-only workspace cookie associates a browser profile with its conversations. Use the same browser profile and hostname when returning. Clearing the cookie loses browser access to that workspace. Set `FINPATH_DB` to choose a different database location. The server binds to loopback for local use.

Run the regression checks from this directory with `python -m unittest discover -s tests`.
