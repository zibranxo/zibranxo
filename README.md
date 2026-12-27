<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/header-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./assets/header-light.svg" />
    <img alt="Arnav Sagar (zibranxo) — Software Engineering student at Delhi Technological University (DTU), Delhi, India. Focus: backend systems, LLM infrastructure, hybrid RAG, and open-source software." src="./assets/header-dark.svg" width="100%" />
  </picture>
</div>

<p align="center">
  <strong>Arnav Sagar</strong> (<code>@zibranxo</code>) &nbsp;·&nbsp; Backend Systems, LLM Infrastructure &amp; Open Source &nbsp;·&nbsp; Delhi, India<br />
  <sub>
    <a href="mailto:arnavsagar_se24b01_038@dtu.ac.in">arnavsagar_se24b01_038@dtu.ac.in</a> &nbsp;·&nbsp;
    <a href="https://linkedin.com/in/arnvsr">linkedin.com/in/arnvsr</a> &nbsp;·&nbsp;
    <a href="https://g.dev/arnvsr">g.dev/arnvsr</a> &nbsp;·&nbsp;
    <a href="https://raw.githubusercontent.com/zibranxo/zibranxo/output/profile.json">profile.json</a>
  </sub>
</p>

<br />

### `01` &nbsp;about

- **Education:** B.Tech in Software Engineering, **Delhi Technological University (DTU)**, Delhi, India
- **Research:** Former Summer Research Intern, **5G Lab, DTU** (real-time edge computer vision & quantized inference over simulated 5G URLLC)
- **Focus:** Fault-tolerant backend systems, distributed ledgers, multi-provider LLM gateways, hybrid RAG & evaluation pipelines, and upstream open-source engineering
<!-- AUTO:OSS_BULLET:START -->
- **Open-source footprint:** **22 merged PRs** and **14 open PRs** across **18 external repositories** (including `mlflow/mlflow`, `EvolvingLMMs-Lab/the-harness`, `pytorch/pytorch`, `vllm-project/vllm`, `BerriAI/litellm`, `keras-team/keras-hub`, `allenai/Olmo-core`)
<!-- AUTO:OSS_BULLET:END -->

<br />

### `02` &nbsp;activity & contributions

<!-- AUTO:METRICS_BLOCK:START -->
<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/zibranxo/zibranxo/output/metrics-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/zibranxo/zibranxo/output/metrics-light.svg" />
    <img alt="GitHub engineering metrics for Arnav Sagar (zibranxo): 722 contributions in the last year, 6-day current streak, 9-day longest streak, 22 merged external OSS pull requests, 14 open pull requests across 18 external repositories, plus language breakdown and 52-week weekly activity sparkline." src="https://raw.githubusercontent.com/zibranxo/zibranxo/output/metrics-dark.svg" width="100%" />
  </picture>
</div>
<!-- AUTO:METRICS_BLOCK:END -->

<br />

<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/zibranxo/zibranxo/output/contributions-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/zibranxo/zibranxo/output/contributions-light.svg" />
    <img alt="Always-visible 52-week GitHub contribution calendar for Arnav Sagar (zibranxo) showing all contribution days permanently with a subtle monochrome sweep overlay." src="https://raw.githubusercontent.com/zibranxo/zibranxo/output/contributions-dark.svg" width="100%" />
  </picture>
</div>

<!-- AUTO:STATS_CAPTION:START -->
<p align="center">
  <sub>
    722 contributions in the last year &nbsp;·&nbsp; 22 merged / 14 open external OSS PRs &nbsp;·&nbsp; 18 external repositories &nbsp;·&nbsp; updated 2026-12-27 &nbsp;·&nbsp; live data in <a href="https://raw.githubusercontent.com/zibranxo/zibranxo/output/profile.json"><code>profile.json</code></a>
  </sub>
</p>
<!-- AUTO:STATS_CAPTION:END -->

<br />

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/divider-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="./assets/divider-light.svg" />
  <img alt="" src="./assets/divider-dark.svg" width="100%" />
</picture>

<br />

### `03` &nbsp;technical stack

| Domain | Technologies |
| :--- | :--- |
| **Languages** | C++20, Python, TypeScript, JavaScript, SQL (PostgreSQL), Rust, Shell |
| **Backend & Systems** | Node.js, FastAPI, REST/SSE APIs, Distributed Idempotency, Double-Entry Ledgers, Redis, PostgreSQL, SQLite (WAL), Docker Compose, Outbox/Webhooks, Prometheus, Grafana, k6, GitHub Actions |
| **LLM & Retrieval** | Multi-Provider LLM Routing, Rate-Limit/Circuit-Breaker Proxies, Hybrid RAG (`bge-m3`, BM25, RRF), HyDE, Cross-Encoder Reranking, CRAG Self-Correction, DeBERTa NLI Filtering, Model Context Protocol (MCP) |
| **ML & Computer Vision** | PyTorch, YOLOv8 Pose, DeepSORT, Autoencoders, CRNN/BiLSTM, CTC & Bahdanau Attention, FP16/INT8 Quantization, CUDA, ChromaDB |

<br />

### `04` &nbsp;selected work

<table>
  <tr>
    <td width="50%" valign="top">
      <strong><a href="https://github.com/zibranxo/paystream">PayStream</a></strong> — Payment Processing Engine<br />
      <sub>C++20 core engine with double-entry ledger, distributed idempotency, fault-tolerant acquirer integration, outbox/webhooks with SSRF checks, T+1 settlements, reconciliation, and Prometheus/Grafana observability.</sub><br /><br />
      <code>C++20</code> <code>Node.js</code> <code>TypeScript</code> <code>React 18</code> <code>PostgreSQL</code> <code>Redis</code> <code>Docker</code>
    </td>
    <td width="50%" valign="top">
      <strong><a href="https://github.com/zibranxo/clasp">CLASP</a></strong> — Multi-Provider LLM API Gateway<br />
      <sub>Anthropic/OpenAI-compatible proxy routing across 18 providers with per-key RPM/TPM tracking, key rotation, circuit breakers, 429 failover, SSE-held priority queueing, and two-tier caching (LRU + SQLite WAL).</sub><br /><br />
      <code>Python</code> <code>asyncio</code> <code>SQLite WAL</code> <code>TypeScript</code> <code>Rust</code>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <strong><a href="https://github.com/zibranxo/rags">RAGS</a></strong> — Hybrid RAG &amp; Evaluation Pipeline<br />
      <sub>Dense + sparse retrieval (<code>BAAI/bge-m3</code>, ChromaDB, BM25, RRF), semantic chunking, HyDE, <code>bge-reranker-v2-m3</code> + MMR, 3-class DistilBERT CRAG self-correction, DeBERTa NLI hallucination filter, and YAML ablation framework.</sub><br /><br />
      <code>Python</code> <code>ChromaDB</code> <code>bge-m3</code> <code>DeBERTa</code> <code>BM25</code>
    </td>
    <td width="50%" valign="top">
      <strong><a href="https://github.com/zibranxo/intrusion-detection-5g">5G Edge Intrusion Detection</a></strong> — 5G Lab, DTU<br />
      <sub>Real-time edge threat-detection pipeline combining YOLOv8 Pose, DeepSORT tracking, geometry-based threat rules, and a trajectory autoencoder with FP16/INT8 quantized CUDA inference targeting sub-25 ms P95 latency over simulated 5G URLLC.</sub><br /><br />
      <code>Python</code> <code>YOLOv8</code> <code>DeepSORT</code> <code>CUDA</code> <code>FP16/INT8</code>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <strong><a href="https://github.com/zibranxo/caf-otsr-net">CAF-OTSRNet</a></strong> — Thermal Super-Resolution<br />
      <sub>Physics-aware, optical-guided cross-attention fusion network trained on 27,000 multi-modal satellite patches (ISRO dataset) for 4× thermal super-resolution and downstream CWSI &amp; SWTI analysis.</sub><br /><br />
      <code>PyTorch</code> <code>Computer Vision</code> <code>Cross-Attention</code> <code>Remote Sensing</code>
    </td>
    <td width="50%" valign="top">
      <strong><a href="https://github.com/zibranxo/jira-sprint-copilot">Jira Sprint Copilot</a></strong> — Agentic Workflow CLI<br />
      <sub>Autonomous Jira sprint orchestrator and workload intelligence CLI with human-in-the-loop approval gates, agent guardrails (<code>SKILL.md</code>), CI, and release automation.</sub><br /><br />
      <code>Python</code> <code>CLI</code> <code>MCP</code> <code>Atlassian Jira</code> <code>Automation</code>
    </td>
  </tr>
</table>

<details>
  <summary><sub>more projects (5 additional repositories)</sub></summary>
  <br />

  - **[Magicpin Vera](https://github.com/zibranxo/magicpin-vera)** — FastAPI + LLM merchant-engagement assistant with trigger-based message composition, post-LLM validation, intent transition handling, auto-reply detection, and multi-provider support.
  - **[OCR-CTC](https://github.com/zibranxo/ocr-ctc)** — Scene-text recognition system built with an 8-layer VGG-style CNN + 2-layer BiLSTM encoder and toggleable CTC and Bahdanau attention decoders (`0.3·CTC + 0.7·Attention` joint loss).
  - **[Auto Mailer](https://github.com/zibranxo/auto-mailer)** — LLM-agnostic outreach orchestration agent that researches target companies and drafts personalized cold emails from resume and company context.
  - **[Human-AI Text Classifier](https://github.com/zibranxo/human-ai-classifier)** — Experimental benchmark comparing classical ML, ensembles, deep learning, and transformer architectures for AI vs. human text detection.
  - **[JAILS](https://github.com/zibranxo/jails)** &amp; **[LLM Safety](https://github.com/zibranxo/llm-safety)** — Hybrid NLP prompt-injection/jailbreak detection, red-teaming, and unsafe-response classification frameworks.

</details>

<br />

### `05` &nbsp;open source

<!-- AUTO:OSS_SECTION:START -->
**22 merged PRs** and **14 open PRs** across **18 external repositories** (39 total pull requests, excluding forks/personal repos).

#### Merged Contributions

| Repository | PRs | Summary |
| :--- | :---: | :--- |
| [`lakshaychhaba0001-sys/openbench-ai`](https://github.com/lakshaychhaba0001-sys/openbench-ai/pulls?q=author%3Azibranxo+is%3Amerged) | 9 | Native Google Gemini & Anthropic Messages adapters, wheel dataset packaging, near-duplicate search speedup, token/cost run diffs, JSONL Unicode fix, Hindi dataset, issue forms |
| [`cassandra/home-information`](https://github.com/cassandra/home-information/pulls?q=author%3Azibranxo+is%3Amerged) | 5 | Event dedup across security boundaries, SensorHistory cold-start dedup, antinode lifecycle hooks, touch gesture fix, full-screen camera toggle |
| [`Brdx47/Ads-Spy`](https://github.com/Brdx47/Ads-Spy/pulls?q=author%3Azibranxo+is%3Amerged) | 4 | Helper APIs (`advertiser_ad_count`, `active_ads`, `ended_ads`), sample dataset, docstring examples |
| [`EvolvingLMMs-Lab/the-harness`](https://github.com/EvolvingLMMs-Lab/the-harness/pulls?q=author%3Azibranxo+is%3Amerged) | 2 | Added Discord Bot and Telegram Bot channel packages |
| [`mlflow/mlflow`](https://github.com/mlflow/mlflow/pulls?q=author%3Azibranxo+is%3Amerged) | 1 | Validate trace existence in `link_prompts_to_trace` (fixes `#24067`) |
| [`selimfirat/pysad`](https://github.com/selimfirat/pysad/pulls?q=author%3Azibranxo+is%3Amerged) | 1 | Input validation for `num_instances`, `num_features`, and `magnitude` |

#### Active Pull Requests (In Review)

| Repository | PRs | Summary |
| :--- | :---: | :--- |
| [`BerriAI/litellm`](https://github.com/BerriAI/litellm/pulls?q=author%3Azibranxo+is%3Aopen) | 3 | Configurable router input truncation, `DELETE /v1/videos/{video_id}` proxy route, Redis budget spend eviction |
| [`exmergo/dex`](https://github.com/exmergo/dex/pulls?q=author%3Azibranxo+is%3Aopen) | 2 | Schedule derivation scaling for deep chains/large schemas, non-BMP round-tripping |
| [`allenai/Olmo-core`](https://github.com/allenai/Olmo-core/pulls?q=author%3Azibranxo+is%3Aopen) | 1 | `DionConfig` / `NorMuonConfig` fixes, 3D+ param flattening, and `Dion3Config` |
| [`IFCA-Advanced-Computing/frouros`](https://github.com/IFCA-Advanced-Computing/frouros/pulls?q=author%3Azibranxo+is%3Aopen) | 1 | Added Optimistic ADWIN drift detector |
| [`interviewstreet/hiring-agent`](https://github.com/interviewstreet/hiring-agent/pulls?q=author%3Azibranxo+is%3Aopen) | 1 | Impact-weighted OSS evidence engine (GraphQL + REST fallback) |
| [`keras-team/keras-hub`](https://github.com/keras-team/keras-hub/pulls?q=author%3Azibranxo+is%3Aopen) | 1 | ViT Hugging Face converter weight prefix handling for unprefixed checkpoints |
| [`openclaw/openclaw`](https://github.com/openclaw/openclaw/pulls?q=author%3Azibranxo+is%3Aopen) | 1 | Non-blocking chat automation badge updates |
| [`pytorch/pytorch`](https://github.com/pytorch/pytorch/pulls?q=author%3Azibranxo+is%3Aopen) | 1 | AOTAutograd: preserve forward output subclass `SymInt` slots on mid-trace specialization |
| [`thedatumorg/TSB-AD`](https://github.com/thedatumorg/TSB-AD/pulls?q=author%3Azibranxo+is%3Aopen) | 1 | Benchmark dataset provenance docs |
| [`vllm-project/vllm`](https://github.com/vllm-project/vllm/pulls?q=author%3Azibranxo+is%3Aopen) | 1 | Speculative Decoding: disable `ReplaySSM` for standalone draft models |
| [`wwrechard/pydlm`](https://github.com/wwrechard/pydlm/pulls?q=author%3Azibranxo+is%3Aopen) | 1 | Dynamic-component feature normalization docs |
<!-- AUTO:OSS_SECTION:END -->

<br />

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/divider-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="./assets/divider-light.svg" />
  <img alt="" src="./assets/divider-dark.svg" width="100%" />
</picture>

<p align="center">
  <sub><em>73 is the 21st prime number. 21's mirror is 12, the 12th prime is 37 — mirror of 73 — and 21 = 7 × 3.</em></sub>
</p>
