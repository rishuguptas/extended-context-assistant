import pytest
from fastapi.testclient import TestClient
from unittest.mock import MagicMock, patch, AsyncMock
from server import app
from memory.schemas import PlaneType, ConversationEntry

client = TestClient(app)

@pytest.fixture
def mock_engine():
    engine = MagicMock()
    engine.get_planes_snapshot.return_value = {
        PlaneType.CONVERSATION: [ConversationEntry(role="user", content="Hi")],
        PlaneType.RULE: [],
        PlaneType.BELIEF: [],
        PlaneType.EXECUTION: []
    }
    engine.get_contextual_prompt_prefix.return_value = "Prefix"
    engine.get_state_of_play_summary.return_value = "Summary"
    engine.get_truncated_history.return_value = []
    engine.soft_limit = 1000
    engine.config = {"test": True}
    return engine

@pytest.fixture
def mock_agent():
    agent = MagicMock()
    agent.chat = AsyncMock(return_value={
        "response": "Hello world",
        "intent": "general",
        "metadata": {"execution_log": "log"}
    })
    return agent

def test_get_state(mock_engine):
    with patch("server.get_engine_for_thread", return_value=mock_engine):
        response = client.get("/state?thread_id=test")
        assert response.status_code == 200
        data = response.json()
        assert data["planes"]["conversation"][0]["content"] == "Hi"
        assert data["metrics"]["internal_limit"] == 1000

@pytest.mark.asyncio
async def test_chat_endpoint(mock_agent):
    with patch("server.get_agent_for_thread", return_value=mock_agent):
        response = client.post("/chat", json={"message": "hello", "thread_id": "test"})
        assert response.status_code == 200
        data = response.json()
        assert data["response"] == "Hello world"
        assert data["metadata"]["intent"] == "general"

def test_list_threads():
    with patch("os.path.exists", return_value=True), \
         patch("os.listdir", return_value=["thread_1", "thread_2"]), \
         patch("os.path.isdir", return_value=True), \
         patch("os.path.getctime", return_value=123456789):
        response = client.get("/threads")
        assert response.status_code == 200
        assert len(response.json()) == 2

def test_create_thread(mock_engine):
    from unittest.mock import mock_open
    with patch("server.get_engine_for_thread", return_value=mock_engine), \
         patch("builtins.open", mock_open()), \
         patch("os.makedirs"):
        response = client.post("/threads", json={"id": "new_thread", "name": "New Thread"})
        assert response.status_code == 200
        assert response.json()["thread_id"] == "new_thread"

def test_delete_thread():
    with patch("os.path.exists", return_value=True), \
         patch("shutil.rmtree") as mock_rm:
        response = client.delete("/threads/test_thread")
        assert response.status_code == 200
        assert mock_rm.called

def test_delete_main_thread_fails():
    response = client.delete("/threads/main")
    assert response.status_code == 400

def test_get_config(mock_engine):
    # Mock health_check to return True
    mock_llm = MagicMock()
    mock_llm.health_check = AsyncMock(return_value=True)
    mock_llm.model = "test-model"
    
    with patch("server.get_engine_for_thread", return_value=mock_engine), \
         patch("server.llm_client", mock_llm):
        response = client.get("/config")
        assert response.status_code == 200
        assert response.json()["llm_model"] == "test-model"

def test_update_config(mock_engine):
    with patch("server.get_engine_for_thread", return_value=mock_engine):
        response = client.post("/config", json={"key": "test", "value": False})
        assert response.status_code == 200
        assert response.json()["config"]["test"] == False
