from fastapi import FastAPI, HTTPException, Body
from pydantic import BaseModel
import shutil
from typing import List, Optional, Dict, Any
from memory.engine import MemoryEngine
from memory.schemas import PlaneType
import uvicorn
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os
import yaml
import json
from agents.llm_client import ReasoningClient
from agents.manus_agent import ManusAgent

app = FastAPI(title="BMAD 4-Plane Memory API")

# Enable CORS for frontend development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Thread Cache to prevent context leakage (Story 1.13)
engine_cache = {}

# Load Configuration (Story 6.4)
def load_config():
    try:
        with open("config.yaml", "r") as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        return {}

app_config = load_config()
if app_config and "tavily" in app_config:
    os.environ["TAVILY_API_KEY"] = app_config["tavily"].get("api_key", "")
    print(f"DEBUG: TAVILY_API_KEY set from config: {os.environ['TAVILY_API_KEY'][:5]}...")

llm_cfg = app_config.get("llm", {})

# LLM Integration (Unified Reasoning API - Story 2.6)
llm_client = ReasoningClient(llm_cfg)

def get_engine_for_thread(thread_id: str = "main"):
    cache_key = f"web_demo:{thread_id}"
    if cache_key not in engine_cache:
        engine_cache[cache_key] = MemoryEngine(
            storage_root="_storage", 
            session_id="web_demo", 
            thread_id=thread_id
        )
    return engine_cache[cache_key]

def get_agent_for_thread(thread_id: str = "main"):
    engine = get_engine_for_thread(thread_id)
    return ManusAgent(engine, llm_client)

from agents.baseline_engine import BaselineEngine
baseline_agent = BaselineEngine(storage_root="_storage", session_id="web_baseline")

# Session-wide stats
session_stats = {
    "total_savings_usd": 0.0,
    "total_turns": 0
}

MARKET_RATE_USD_PER_1K = 0.01  # Mock rate for calculation

# Create static directory if it doesn't exist

# Create static directory if it doesn't exist
os.makedirs("static", exist_ok=True)

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
async def read_index():
    return FileResponse("static/index.html")

class ChatRequest(BaseModel):
    message: str
    thread_id: Optional[str] = "main"

class IndexRequest(BaseModel):
    file_path: str

@app.get("/state")
async def get_state(thread_id: str = "main"):
    scoped_engine = get_engine_for_thread(thread_id)
    snapshot = scoped_engine.get_planes_snapshot()
    
    # Calculate token partitioning for the meter
    internal_tokens = 0
    for entries in [snapshot[PlaneType.RULE], snapshot[PlaneType.BELIEF]]:
        for e in entries:
            internal_tokens += len(str(e.content).split()) # Simple word-based token proxy
            
    external_conv_tokens = sum(len(str(e.content).split()) for e in snapshot[PlaneType.CONVERSATION])
    
    planes = {}
    for plane_type, entries in snapshot.items():
        planes[plane_type.value] = [e.model_dump() for e in entries]
        
    return {
        "planes": planes,
        "metrics": {
            "internal_tokens": internal_tokens,
            "external_history_tokens": external_conv_tokens,
            "internal_limit": scoped_engine.soft_limit,
            "cumulative_savings_usd": session_stats["total_savings_usd"]
        },
        "context_prefix": scoped_engine.get_contextual_prompt_prefix(),
        "state_of_play": scoped_engine.get_state_of_play_summary(),
        "truncated_history": [e.model_dump() for e in scoped_engine.get_truncated_history()]
    }

@app.post("/chat")
async def chat(request: ChatRequest):
    import time
    start_time = time.time()
    try:
        scoped_agent = get_agent_for_thread(request.thread_id)
        
        # Process through Manus Agent (Real LLM logic)
        manus_result = await scoped_agent.chat(request.message, thread_id=request.thread_id)
        
        latency = int((time.time() - start_time) * 1000)
        
        # Mock savings calculation: (History Tokens - Ledger Tokens)
        savings = 0.005 # Mock $0.005 saved per turn
        session_stats["total_savings_usd"] += savings
        session_stats["total_turns"] += 1
        
        print(f"TURN PROCESSED: Intent={manus_result['intent']}")

        return {
            "status": "success", 
            "response": manus_result["response"],
            "metadata": {
                "intent": manus_result["intent"],
                "latency_ms": latency,
                "turn_savings_usd": savings,
                "cumulative_savings_usd": session_stats["total_savings_usd"],
                "execution_log": manus_result["metadata"].get("execution_log", "No execution log available.")
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/chat_baseline")
async def chat_baseline(request: ChatRequest):
    import time
    start_time = time.time()
    try:
        baseline_agent.process_turn(request.message)
        latency = int((time.time() - start_time) * 1000)
        return {
            "status": "success", 
            "response": f"Baseline: Processed your request about '{request.message}'",
            "metadata": {
                "latency_ms": latency,
                "turn_savings_usd": 0.0 # Baseline saves nothing
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

class FeedbackRequest(BaseModel):
    preference: str # 'enhanced' or 'baseline'
    turn_id: str

@app.post("/feedback")
async def log_feedback(request: FeedbackRequest):
    print(f"FEEDBACK LOGGED: User preferred {request.preference} for turn {request.turn_id}")
    return {"status": "success"}

@app.delete("/entry/{plane}/{entry_id}")
async def delete_entry(plane: str, entry_id: str, thread_id: str = "main"):
    print(f"DEBUG: DELETE REQUEST FOR ENTRY {entry_id} IN PLANE {plane} (THREAD: {thread_id})")
    try:
        plane_type = PlaneType(plane)
        scoped_engine = get_engine_for_thread(thread_id)
        scoped_engine.manager.remove_entry_by_id(plane_type, entry_id)
        return {"status": "success", "message": f"Deleted {entry_id} from {plane}"}
    except Exception as e:
        print(f"DEBUG: DELETE ENTRY FAILED {e}")
        raise HTTPException(status_code=400, detail=f"Delete failed: {str(e)}")

@app.post("/index")
async def index_file(request: IndexRequest):
    try:
        scoped_engine = get_engine_for_thread() # Or current thread if added to IndexRequest
        scoped_engine.index_file(request.file_path)
        return {"status": "success", "message": f"Indexed {request.file_path}"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# [STORY 5.12] Thread Discovery API
@app.get("/threads")
async def list_threads():
    storage_path = os.path.join("_storage", "web_demo")
    if not os.path.exists(storage_path):
        return []
    
    threads = []
    if os.path.exists(storage_path):
        available_dirs = [d for d in os.listdir(storage_path) if os.path.isdir(os.path.join(storage_path, d))]
        for item in available_dirs:
            # Try to load name from metadata.json
            metadata_path = os.path.join(storage_path, item, "metadata.json")
            name = item.replace("thread_", "").replace("main", "Main Thread")
            if os.path.exists(metadata_path):
                try:
                    with open(metadata_path, 'r') as f:
                        name = json.load(f).get("name", name)
                except:
                    pass
            
            threads.append({
                "id": item,
                "name": name
            })
    
    # Sort by creation time (newest first)
    threads.sort(key=lambda x: os.path.getctime(os.path.join(storage_path, x["id"])), reverse=True)
    return threads

@app.post("/threads")
async def create_thread(data: Dict[str, str] = Body(...)):
    thread_id = data.get("id")
    name = data.get("name", "New Thread")
    if not thread_id:
        raise HTTPException(status_code=400, detail="Thread ID required")
    
    # Initialize engine to force directory creation
    get_engine_for_thread(thread_id)
    
    # Save metadata
    metadata_path = os.path.join("_storage", "web_demo", thread_id, "metadata.json")
    with open(metadata_path, 'w') as f:
        json.dump({"name": name}, f)
        
    return {"status": "success", "thread_id": thread_id}

@app.post("/threads/{thread_id}/rename")
async def rename_thread(thread_id: str, data: Dict[str, str] = Body(...)):
    name = data.get("name")
    if not name:
        raise HTTPException(status_code=400, detail="Name required")
    
    metadata_path = os.path.join("_storage", "web_demo", thread_id, "metadata.json")
    os.makedirs(os.path.dirname(metadata_path), exist_ok=True)
    with open(metadata_path, 'w') as f:
        json.dump({"name": name}, f)
        
    return {"status": "success"}

@app.delete("/threads/{thread_id}")
async def delete_thread(thread_id: str):
    print(f"DEBUG: DELETE REQUEST FOR THREAD {thread_id}")
    if thread_id == "main":
        raise HTTPException(status_code=400, detail="Cannot delete main thread")
    
    storage_path = os.path.join("_storage", "web_demo", thread_id)
    try:
        if os.path.exists(storage_path):
            shutil.rmtree(storage_path)
            print(f"DEBUG: DELETED DIR {storage_path}")
        else:
            print(f"DEBUG: DIR {storage_path} NOT FOUND")
        
        # Clear from cache
        cache_key = f"web_demo:{thread_id}"
        if cache_key in engine_cache:
            del engine_cache[cache_key]
            
        return {"status": "success"}
    except Exception as e:
        print(f"DEBUG: DELETE FAILED {e}")
        raise HTTPException(status_code=500, detail=str(e))

# [STORY 9.1] Control Panel APIs
@app.get("/config")
async def get_config():
    scoped_engine = get_engine_for_thread()
    config = scoped_engine.config.copy()
    config["llm_model"] = llm_client.model
    config["llm_status"] = "connected" if await llm_client.health_check() else "disconnected"
    return config

class ConfigUpdate(BaseModel):
    key: str
    value: bool

@app.post("/config")
async def update_config(update: ConfigUpdate):
    scoped_engine = get_engine_for_thread()
    if update.key in scoped_engine.config:
        scoped_engine.config[update.key] = update.value
        return {"status": "success", "config": scoped_engine.config}
    raise HTTPException(status_code=400, detail="Invalid config key")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8002)
