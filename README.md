# 🤖 Intelligent FAQ Assistant

> An Azure Function that answers employee questions by retrieving grounded answers from a company knowledge base — powered by an Azure AI Foundry Agent with built-in file search, conversation memory, and source citations.

Built as part of **Week 2 — Use Case 2**: developing and deploying AI-powered applications on Azure.

---

## ✨ Features

- 🚀 **Serverless HTTP API** — built on Azure Functions, scales automatically
- 📚 **Retrieval-grounded answers** — powered by Azure AI Foundry Agent Service's **File Search** tool, backed by an uploaded knowledge base document
- 💬 **Multi-turn conversation memory** — follow-up questions understand prior context, no client-side history tracking required
- 📎 **Source document citations** — every answer includes which document it was drawn from
- 🔐 **Keyless authentication** — the Function App uses a **Managed Identity** to call the AI agent; no API keys stored anywhere
- 🛡️ **Graceful error handling** — clear, structured JSON errors for invalid input
- 📊 **Full observability** — request/response logging via Application Insights

---

## 🏗️ Architecture

```
        Client
          │
          ▼
 ┌─────────────────────┐
 │   Azure Function    │   HTTP Trigger · Python · Linux Consumption Plan
 │   /api/faq          │   Authenticates via System-Assigned Managed Identity
 └─────────┬───────────┘
           │
           ▼
 ┌────────────────────────┐
 │ Azure AI Foundry Agent │   "FAQ-Assistant" — o4-mini + File Search tool
 │ (Agent Service)        │
 └─────────┬──────────────┘
           │
           ▼
 ┌──────────────────────────┐
 │  Vector Store            │   Indexed knowledge base document
 │  (HR_Policies_FAQ.docx)  │
 └──────────────────────────┘

           │
           ▼
     JSON Response
     (answer + sources + response_id)

           │
           ▼
 ┌──────────────────────┐
 │ Application Insights │   Logs, telemetry, monitoring
 └──────────────────────┘
```

| Layer | Technology |
|---|---|
| **Compute** | Azure Functions (Consumption plan, Python 3.13, Linux) |
| **AI Agent** | Azure AI Foundry Agent Service — `o4-mini` + File Search tool |
| **Knowledge Base** | Vector store, auto-indexed from an uploaded `.docx` FAQ document |
| **SDK** | `azure-ai-projects`, `azure-identity` |
| **Auth** | System-assigned Managed Identity → `Cognitive Services User` role on the Foundry resource |
| **Monitoring** | Application Insights |
| **Source Control** | GitHub |

---

## 📡 API Reference

### `POST /api/faq`

#### Request Body

| Field | Type | Required | Description |
|---|---|---|---|
| `question` | `string` | ✅ Yes | The employee's question |
| `previous_response_id` | `string` | ❌ No | Pass the `response_id` from a prior answer to continue that conversation with context |

#### Example Request — first question

```json
{
  "question": "How many paid leave days do I get per year?"
}
```

#### Example Request — follow-up (with context)

```json
{
  "question": "What about sick leave?",
  "previous_response_id": "resp_010b3fd066ed8c33006a495d5216788190be262f000e4eceb0"
}
```

#### ✅ Success Response — `200 OK`

```json
{
  "answer": "Full-time employees are entitled to 24 days of paid leave per calendar year, accrued at 2 days per month...",
  "response_id": "resp_010b3fd066ed8c33006a495d5216788190be262f000e4eceb0",
  "sources": ["HR_Policies_FAQ.docx"]
}
```

#### ⚠️ Error Responses — `400 Bad Request`

```json
{ "error": "Request body must be valid JSON." }
```
```json
{ "error": "Please provide a 'question' field." }
```

#### 🔥 Error Response — `500 Internal Server Error`

```json
{ "error": "Something went wrong while generating the answer." }
```

---

## 🧠 Key Implementation Decisions

- **Agent-managed retrieval over manual RAG** — rather than building a custom chunking/embedding/vector-search pipeline, the knowledge base is handled entirely by Azure AI Foundry's **File Search** tool, which auto-chunks, embeds, and indexes uploaded documents into a vector store. This is the same underlying pattern (RAG), just using a managed service instead of custom infrastructure.
- **Conversation memory via response chaining, not sessions** — the Foundry Agent's `create_session` API is designed for a different (hosted/containerized) agent pattern. For this prompt-style agent, conversation context is instead maintained using OpenAI's standard `previous_response_id` chaining: each response returns an ID, and the caller passes it back to continue the thread. No server-side history storage needed.
- **Keyless authentication via Managed Identity** — instead of an API key, the Function App has a system-assigned Managed Identity, granted the `Cognitive Services User` role directly on the Foundry resource. This avoids storing any secret at all, and access can be revoked instantly by removing the role assignment.
- **Source citations extracted from file search annotations** — the agent's raw response includes `file_citation` annotations pointing to the source filename for any retrieved content. These are parsed out and returned alongside the answer, satisfying the "show source document" enhancement with no extra infrastructure.
- **Graceful input validation** — invalid JSON and a missing `question` field are both caught explicitly and return clear 400 errors.

---

## 📁 Project Structure

```
.
├── function_app.py       # Function code — HTTP trigger + agent-calling logic
├── requirements.txt      # Python dependencies (azure-functions, azure-ai-projects, azure-identity)
├── host.json               # Azure Functions host configuration
├── local.settings.json     # Local-only settings (gitignored — not in repo)
└── .gitignore
```

---

## 🖥️ Running Locally

**1. Set up your environment**
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

**2. Sign in to Azure** (used locally in place of a Managed Identity)
```bash
az login
```

**3. Run it**
```bash
func start
```

**4. Test it**
```powershell
Invoke-RestMethod -Uri "http://localhost:7071/api/Faq" `
  -Method Post -ContentType "application/json" `
  -Body '{"question": "How many paid leave days do I get per year?"}'
```

---

## ☁️ Deployment

Deployed to **Azure Functions** (Consumption plan) via:

```bash
func azure functionapp publish <your-function-app-name>
```

**Authentication setup (one-time, cloud-side):**
1. Enabled **System-assigned Managed Identity** on the Function App
2. Granted that identity the **Cognitive Services User** role on the Azure AI Foundry resource via Access Control (IAM)

No API keys are stored in App Settings — the Function App authenticates to the AI agent purely through its Azure identity.

Application Insights is linked automatically at the Function App level — existing `logging.info` / `logging.error` calls flow straight into it with zero extra configuration.

> 🔐 **Note:** The live endpoint URL is intentionally not published in this README to prevent unauthorized use and unexpected AI usage costs.

---

## 🔭 Possible Future Enhancements

- 👍 **Feedback endpoint** (`/api/feedback`) — capture Helpful / Not Helpful ratings per `response_id`, logged to Application Insights for trend analysis
- 🗄️ Persist conversation and feedback history in a database instead of relying purely on log queries
- 📄 Support multiple knowledge base documents with per-department routing
- 🌐 Add a simple web chat frontend

---

<p align="center"><i>Built with 🐍 Python, ☁️ Azure Functions, and 🤖 Azure AI Foundry Agent Service</i></p>
