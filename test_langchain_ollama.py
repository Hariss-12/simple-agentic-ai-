from langchain_ollama import ChatOllama

llm = ChatOllama(
    model="qwen3:latest",
    temperature=0
)

response = llm.invoke("Say exactly: LangChain and Ollama are connected.")

print(response.content)