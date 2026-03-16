# BMAD New Project (Public Export)

This project demonstrates a 4-Plane Memory architecture paired with a tool-augmented ReAct loop, capable of detailed execution tracing, source citation retrieval, and strict hallucination mitigation.

## Setup Instructions

### 1. Prerequisites
- Python 3.9+
- [Ollama](https://ollama.ai/) installed and running locally. We use `llama3.1-local` or `llama3.2` models as default logic engines.
- (Optional) Valid API keys for remote LLMs (e.g. GitHub/Azure endpoints for GPT-4o usage).

### 2. Environment Configuration

To keep the application secure, **never commit your API keys** to version control. Set the following environment variables on your machine or configure them in a `.env` file at the root.

#### Required Keys:
- **`TAVILY_API_KEY`**: We depend on Tavily for real-time web search capability.
  - Sign up at [Tavily](https://tavily.com/)
  - Export it in your environment: `export TAVILY_API_KEY="tvly-xxx..."`

#### Optional LLM Keys (If using remote endpoints instead of Ollama):
- **`REASONING_API_KEY`** (e.g., GitHub Personal Access Token if pulling from GitHub Models)
- **`REASONING_API_URL`** (e.g., `https://models.inference.ai.azure.com`)
- **`REASONING_MODEL`** (e.g., `gpt-4o`)

### 3. Installation

1. Clone this repository:
   ```bash
   git clone <your-github-repo-url>
   cd bmad_new_project
   ```

2. Create a virtual environment and install dependencies:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
   *(If a requirements.txt is missing, install the core dependencies via: `pip install fastapi uvicorn httpx pydantic...`)*

### 4. Running the Application

1. Make sure Ollama is running (`ollama serve`).
2. Run the main server (if applicable) or test the experiment module directly:
   ```bash
   python experiments/full_pipeline_proto.py
   ```

## CI/CD Pipeline Configuration
A basic GitHub Actions workflow has been added in `.github/workflows/ci.yml`. It runs Python tests automatically on every Push and Pull Request to `main`. To use deployment actions, simply uncomment the deployment blocks and configure your target environment secrets via GitHub Repo Settings > Secrets.
