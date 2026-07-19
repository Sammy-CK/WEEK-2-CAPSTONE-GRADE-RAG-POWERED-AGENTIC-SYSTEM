from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_classic.agents import create_tool_calling_agent, AgentExecutor
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_community.chat_message_histories import ChatMessageHistory
from llama_index.core import SimpleDirectoryReader, VectorStoreIndex
from llama_index.core.node_parser import SentenceSplitter
from middleware.pii_masking import PrivacyCompliancePipeline
from tools.math_tool import calculate_medication_volume
from tools.knowledge_tool import create_knowledge_tool
import os

load_dotenv()

# Initialize LLM
llm = ChatOpenAI(model=os.getenv("MODEL"), temperature=0.0, api_key=os.getenv("OPENAI_API_KEY"))

# Privacy-masking middleware (mask before LLM, de-mask after output)
pii_pipeline = PrivacyCompliancePipeline()

# Load Knowledge Base
reader = SimpleDirectoryReader(f"{os.getenv('KNOWLEDGE_MANUAL_PATH')}")
documents = reader.load_data()
parser = SentenceSplitter(chunk_size=256, chunk_overlap=30)
nodes = parser.get_nodes_from_documents(documents)
index = VectorStoreIndex(nodes)
base_query_engine = index.as_query_engine(similarity_top_k=2)

# Define Tools
knowledge_tool = create_knowledge_tool(base_query_engine)
tools = [knowledge_tool, calculate_medication_volume]

# Define Prompt Template (chat_history placeholder enables session memory)
prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "You are an AfyaPlus assistant. Remember the patient across turns. "
        "Use query_afyaplus_knowledge_vault for policy and guidelines questions. "
        "Use calculate_medication_volume for medication volume calculations.",
    ),
    ("placeholder", "{chat_history}"),
    ("human", "{input}"),
    ("placeholder", "{agent_scratchpad}"),
])

# Create Agent
agent = create_tool_calling_agent(llm, tools, prompt)
executor = AgentExecutor(agent=agent, tools=tools, verbose=True)

# Stateful conversation memory
store = {}

def get_session_history(session_id: str):
    if session_id not in store:
        store[session_id] = ChatMessageHistory()
    return store[session_id]

agent_with_memory = RunnableWithMessageHistory(
    executor,
    get_session_history,
    input_messages_key="input",
    history_messages_key="chat_history",
)

session_config = {"configurable": {"session_id": "patient-001"}}

def run_secure_turn(user_input: str) -> str:
    """Mask PII before the agent runs; restore PII in the final local output."""
    masked = pii_pipeline.transform_and_mask_payload(user_input)
    result = agent_with_memory.invoke(
        {"input": masked["compliant_payload"]},
        session_config,
    )
    raw_output = result.get("output", "No output returned")
    return pii_pipeline.demask_response_payload(raw_output, masked["secure_vault"])


# Run agent with PII masking, tools, and memory
try:
    print(run_secure_turn("What is the reimbursement timeline for staff travel claims?"))
    print(run_secure_turn(
        "My email is achieng@example.com and phone is 0712345678. "
        "What does AfyaPlus policy say about masking patient data?"
    ))
    print(run_secure_turn(
        "If each patient needs 250 mg and we have 8 patients, what is the total medication volume?"
    ))
    print(run_secure_turn(
        "summarize the chat current history in a paragraph"
    ))
except Exception as e:
    print(f"Error running agent: {e}")