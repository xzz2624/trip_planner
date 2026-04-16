import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv("config.env")

llm = ChatOpenAI(
    model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
    api_key=os.getenv("OPENAI_API_KEY"),
    temperature=0.2,
    timeout=60,
)

resp = llm.invoke("请用一句话介绍杭州旅游。")
print(resp.content)