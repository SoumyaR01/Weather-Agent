import streamlit as st
import asyncio
import os
import traceback
from dotenv import load_dotenv

from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_groq import ChatGroq
from langgraph.prebuilt import create_react_agent

load_dotenv()

def check_environment():
    """Check if all required environment variables are set"""
    groq_key = os.getenv("GROQ_API_KEY")
    if not groq_key:
        return False, "GROQ_API_KEY not found in environment"
    if len(groq_key) < 10:
        return False, "GROQ_API_KEY appears to be invalid (too short)"
    return True, "Environment OK"

@st.cache_resource(show_spinner=False)
def setup_agent():
    """Setup the MCP client and agent with detailed error reporting"""
 
    env_ok, env_msg = check_environment()
    if not env_ok:
        return None, None, None, f"Environment Error: {env_msg}"
    
    try:

        st.write("Setting up MCP client...")
        client = MultiServerMCPClient({
            "weather": {
                "url": "http://localhost:8000/mcp",
                "transport": "streamable_http",
            }
        })
        

        st.write("Getting tools from MCP server...")
        tools = asyncio.run(client.get_tools())
        st.write(f"Found {len(tools)} tools")
        

        st.write("Setting up Groq model...")
        os.environ["GROQ_API_KEY"] = os.getenv("GROQ_API_KEY")
        model = ChatGroq(model="qwen/qwen3-32b")
        

        st.write("Creating agent...")
        agent = create_react_agent(model, tools)
        
        return agent, None, client, "Success"  # loop is not needed with asyncio.run
        
    except Exception as e:
        error_details = f"Setup Error: {str(e)}\n\nFull traceback:\n{traceback.format_exc()}"
        return None, None, None, error_details

def main():
    st.title("🌤️ Weather Agent")
    st.markdown("Ask me about the weather in any location!")
    
    # Environment check
    env_ok, env_msg = check_environment()
    if not env_ok:
        st.error(f"{env_msg}")
        st.info("Please set your GROQ_API_KEY in the .env file")
        return
    
    st.success(f"{env_msg}")
    
    # Setup section
    with st.expander("Setup Status", expanded=True):
        setup_button = st.button("Initialize Agent")
        
        if setup_button:
            with st.spinner("Setting up agent..."):
                agent, loop, client, status = setup_agent()
                
                if agent is None:
                    st.error("Setup failed!")
                    st.code(status, language="text")
                    return
                else:
                    st.success("Agent setup successful!")
                    st.session_state.agent = agent
                    st.session_state.client = client
    
    # Check if agent is ready
    if 'agent' not in st.session_state:
        st.warning("Please initialize the agent first")
        st.info("1. Make sure weather server is running: `python weather.py`\n2. Click 'Initialize Agent' above")
        return
    
    # Initialize session state for messages
    if 'messages' not in st.session_state:
        st.session_state.messages = []
    
    # User input
    user_input = st.text_input(
        "Enter your weather query:", 
        placeholder="e.g., What's the weather in California?"
    )
    
    col1, col2, col3 = st.columns([1, 1, 3])
    with col1:
        submit = st.button("Ask", type="primary")
    with col2:
        if st.button("Clear"):
            st.session_state.messages = []
            st.rerun()
    
    # Process user query
    if submit and user_input:
        st.session_state.messages.append({"role": "user", "content": user_input})
        
        try:
            with st.spinner("Getting weather information..."):
                response = asyncio.run(
                    st.session_state.agent.ainvoke({
                        "messages": [{"role": "user", "content": user_input}]
                    })
                )
                
                agent_response = response['messages'][-1].content
                st.session_state.messages.append({"role": "assistant", "content": agent_response})
                
        except Exception as e:
            st.error(f"Query failed: {str(e)}")
            st.code(traceback.format_exc(), language="text")
    
    # Display conversation
    if st.session_state.messages:
        st.markdown("### Conversation")
        for i, message in enumerate(st.session_state.messages):
            if message["role"] == "user":
                st.markdown(f"**You:** {message['content']}")
            else:
                st.markdown(f"**🤖 Agent:** {message['content']}")
    
    # Debug section
    with st.expander("Debug Info"):
        if st.button("Test MCP Connection"):
            try:
                tools = asyncio.run(
                    st.session_state.client.get_tools()
                )
                st.success(f"MCP Connection OK - {len(tools)} tools available")
                for tool in tools:
                    st.write(f"- **{tool.name}**: {tool.description}")
            except Exception as e:
                st.error(f"MCP Connection Failed: {e}")
        
        st.markdown("**Server Requirements:**")
        st.code("python weather.py", language="bash")
        st.markdown("**Expected URL:** http://localhost:8000/mcp")

if __name__ == "__main__":
    main()