import streamlit as st
import asyncio
import os

from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_groq import ChatGroq
from langgraph.prebuilt import create_react_agent
from dotenv import load_dotenv

load_dotenv()
os.environ["TAVILY_API_KEY"] = os.getenv("TAVILY_API_KEY")
os.environ["GROQ_API_KEY"] = os.getenv("GROQ_API_KEY")

@st.cache_resource(show_spinner=False)
def setup_agent():
    client = MultiServerMCPClient(
        {
            # Only weather tool
            "weather": {
                "url": "http://localhost:8000/mcp",
                "transport": "streamable_http",
            }
        }
    )
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    tools = loop.run_until_complete(client.get_tools())
    model = ChatGroq(model="qwen/qwen3-32b")
    agent = create_react_agent(model, tools)
    return agent, loop

st.title("Weather Agent (LangChain MCP + Groq)")
user_query = st.text_input("Ask a weather question:")
submit = st.button("Submit")

if submit and user_query:
    agent, loop = setup_agent()
    try:
        response = loop.run_until_complete(agent.ainvoke(
            {"messages": [{"role": "user", "content": user_query}]}
        ))
        st.markdown(f"**Agent Response:** {response['messages'][-1].content}")
    except Exception as e:
        st.error(f"Error: {e}")
