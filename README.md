> 📈 **free trading signals — daily picks** — [subscribe here](https://194-242-56-10.sslip.io/m/gh)

# α AlphaAgent: Cross-Market Intelligent Investment Research and Quantitative Risk Control Terminal

> **An AI investment research workstation combining buy-side fundamental depth with quantitative, deterministic risk control (A-shares / Hong Kong stocks / US stocks)**  
> *Deterministic Financial Computing × Page-Aware Financial RAG × Multi-Factor Quant Radar*

---

## 🎯 Project Background and Pain Points

General-purpose large language models (LLMs), when applied directly to institutional securities research, suffer from three core pain points:

1. **Numerical and Arithmetic Hallucination**: When performing cross-currency exchange rate conversions, A/H share premium calculations, or PE/PB valuation comparisons, models are highly prone to floating-point mental arithmetic errors.
2. **Data Blindness and Staleness**: Static models cannot access intraday real-time stock prices, true market-wide turnover across the Shanghai/Shenzhen/Beijing exchanges, or the latest official financial statement metrics of peer companies dynamically mentioned in the conversation.
3. **Context Fragmentation in Long Documents**: Traditional fixed-length chunking breaks the structure of consolidated income statements and balance sheets in PDF financial reports, and lacks a strict page-number traceability mechanism.

**AlphaAgent** builds a three-layer closed-loop architecture: **pre-computation Python deterministic quantitative calculations + in-process injection of multi-source official data + post-generation regex-based anti-hallucination auditing (Post-Generation Guardrail)**. This strips the LLM of any arithmetic mental calculation and lets it focus on business-logic attribution and long/short scenario analysis.

---

## 🖥️ Terminal Interface Preview (Deep-Sea Professional Terminal UI)

| Market Overview (Real-time Indices / Sector Heat / Market Breadth / Peer Valuation) | Equity Research (Intraday and Daily K-line Toggle / Core Financials / A-H Cross-Market Conversion) |
| :---: | :---: |
| ![Market Overview](assets/dashboard_overview.png) | ![Equity Research](assets/equity_research.png) |

---

## 🏗️ Core System Architecture and Four Major Modules

| Module File | Architectural Layer | Core Engineering Capabilities and Business Logic |
| :--- | :--- | :--- |
| **`01_quant_data.py`** | **Cross-Market Data Collection Layer** | Uses `ThreadPoolExecutor` to concurrently fetch real-time quotes for US/HK/A-share markets, Eastmoney's official F10 financial statement database, and US stock fundamental data from Finviz; deterministically calculates SaaS `Rule of 40` and `dynamic PEG`. |
| **`02_fundamental_agent.py`** | **Buy-Side Fundamental Analysis Layer** | Injects precise time

---

### 📡 Signals & updates

- **free trading signals — daily picks** → https://194-242-56-10.sslip.io/m/gh
- Daily picks, fresh setups. [Open →](https://194-242-56-10.sslip.io/m/gh)
