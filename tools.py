import os
import re
import smtplib
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr

import requests

from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter
from langchain_ollama import OllamaEmbeddings, ChatOllama
from langchain_community.vectorstores import Chroma
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough, RunnableLambda
from langchain_community.retrievers import BM25Retriever
from langchain_classic.retrievers import EnsembleRetriever
from sentence_transformers import CrossEncoder


CITY_CODE_MAP: dict[str, str] = {}
FALLBACK_CITY_CODE_MAP = {
    "北京": "101010100",
    "上海": "101020100",
    "广州": "101280101",
    "深圳": "101280601",
    "杭州": "101210101",
    "重庆": "101040100",
    "成都": "101270101",
    "武汉": "101200101",
}


def load_city_codes() -> None:
    try:
        response = requests.get("http://cdn.sojson.com/_city.json", timeout=5)
        response.raise_for_status()
        for city in response.json():
            city_name = city.get("city_name")
            city_code = city.get("city_code")
            if city_name and city_code:
                CITY_CODE_MAP[city_name] = city_code
    except Exception:
        CITY_CODE_MAP.update(FALLBACK_CITY_CODE_MAP)


def get_weather_json(city_name: str) -> dict:
    if not CITY_CODE_MAP:
        load_city_codes()

    city_name = (city_name or "").strip()
    if city_name not in CITY_CODE_MAP:
        return {"code": 404, "msg": f"未找到城市：{city_name}", "data": None}

    try:
        response = requests.get(
            f"http://t.weather.sojson.com/api/weather/city/{CITY_CODE_MAP[city_name]}",
            timeout=5,
        )
        response.raise_for_status()
        data = response.json()
        return {
            "code": 200,
            "msg": "查询成功",
            "data": {
                "city": data["cityInfo"]["city"],
                "temperature": data["data"]["wendu"],
                "humidity": data["data"]["shidu"],
                "today_weather": data["data"]["forecast"][0]["type"],
                "low_temperature": data["data"]["forecast"][0]["low"],
                "high_temperature": data["data"]["forecast"][0]["high"],
            },
        }
    except Exception as error:
        return {"code": 500, "msg": f"天气查询失败：{error}", "data": None}


def get_current_time() -> dict:
    now = datetime.now()
    weekdays = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]
    return {
        "code": 200,
        "msg": "查询成功",
        "data": {
            "current_time": now.strftime("%H:%M:%S"),
            "current_date": now.strftime("%Y-%m-%d"),
            "weekday": now.strftime("%A"),
            "weekday_cn": weekdays[now.weekday()],
            "full_datetime": now.strftime("%Y-%m-%d %H:%M:%S"),
        },
    }


def get_stock_price_cn(ticker: str) -> dict:
    ticker = str(ticker or "").strip()
    if not ticker:
        return {"code": 400, "msg": "股票代码不能为空", "data": None}

    try:
        if ticker.startswith("6"):
            code = f"sh{ticker}"
        else:
            code = f"sz{ticker}"

        url = f"https://hq.sinajs.cn/list={code}"
        headers = {"Referer": "https://finance.sina.com/"}
        res = requests.get(url, headers=headers, timeout=5)
        res.raise_for_status()

        data = res.text.split('"')[1].split(',')

        if len(data) < 3:
            return {"code": 404, "msg": f"未找到股票：{ticker}", "data": None}

        result = {
            "name": data[0],
            "ticker": ticker,
            "current_price": float(data[3]),
            "open": float(data[1]),
            "last_close": float(data[2]),
            "high": float(data[4]),
            "low": float(data[5]),
            "change_percent": round((float(data[3]) - float(data[2])) / float(data[2]) * 100, 2),
        }
        return {"code": 200, "msg": "查询成功", "data": result}
    except Exception as error:
        return {"code": 500, "msg": f"股价查询失败：{error}", "data": None}


def is_valid_email(email: str) -> bool:
    return re.match(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$", email or "") is not None


def send_email(to_email: str, subject: str, body: str) -> dict:
    if not is_valid_email(to_email):
        return {"code": 400, "msg": f"邮箱格式不合法：{to_email}", "data": None}
    if not subject or not body:
        return {"code": 400, "msg": "邮件主题和正文不能为空", "data": None}

    smtp_server = os.environ.get("SMTP_SERVER", "smtp.qq.com")
    smtp_port = int(os.environ.get("SMTP_PORT", "587"))
    smtp_username = os.environ.get("SMTP_USERNAME", "")
    smtp_password = os.environ.get("SMTP_PASSWORD", "")
    from_email = os.environ.get("FROM_EMAIL", "")
    from_name = os.environ.get("FROM_NAME", "AI Agent")

    if not smtp_username or not smtp_password or not from_email:
        return {"code": 500, "msg": "邮件服务配置不完整", "data": None}

    try:
        message = MIMEMultipart()
        message["From"] = formataddr((from_name, from_email))
        message["To"] = to_email
        message["Subject"] = subject
        message.attach(MIMEText(body, "plain", "utf-8"))

        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(smtp_username, smtp_password)
        server.sendmail(from_email, [to_email], message.as_string())
        server.quit()

        return {
            "code": 200,
            "msg": "邮件发送成功",
            "data": {
                "to_email": to_email,
                "subject": subject,
                "sent_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            },
        }
    except Exception as error:
        return {"code": 500, "msg": f"邮件发送失败：{error}", "data": None}


def send_dingtalk_message(
    webhook_url: str, content: str, at_mobiles: list[str] | None = None, is_at_all: bool = False
) -> dict:
    if not webhook_url or not content:
        return {"code": 400, "msg": "Webhook 和消息内容不能为空", "data": None}

    try:
        response = requests.post(
            webhook_url,
            json={
                "msgtype": "text",
                "text": {"content": content},
                "at": {"atMobiles": at_mobiles or [], "isAtAll": is_at_all},
            },
            timeout=10,
        )
        response.raise_for_status()
        result = response.json()

        if result.get("errcode") == 0:
            return {
                "code": 200,
                "msg": "钉钉消息发送成功",
                "data": {"sent_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")},
            }

        return {
            "code": 500,
            "msg": f"钉钉消息发送失败：{result.get('errmsg', '未知错误')}",
            "data": result,
        }
    except Exception as error:
        return {"code": 500, "msg": f"钉钉消息发送失败：{error}", "data": None}


md_text = ""
splits = []
vector_retriever = None
bm25_retriever = None
ensemble_retriever = None
reranker = None
llm = None
rag_chain = None


def load_rag_components():
    global md_text, splits, vector_retriever, bm25_retriever, ensemble_retriever, reranker, llm, rag_chain
    
    base_dir = os.path.dirname(os.path.dirname(__file__))
    md_file = os.path.join(base_dir, "《智能应用系统设计》课程介绍.md")
    chroma_dir = os.path.join(base_dir, "chroma_db")
    
    with open(md_file, encoding="utf-8") as f:
        md_text = f.read()

    header_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=[("#", "h1"), ("##", "h2"), ("###", "h3")],
        strip_headers=False,
    )
    header_splits = header_splitter.split_text(md_text)

    char_splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50,
        separators=["\n\n", "\n", "。", "，", " ", ""],
    )
    splits = char_splitter.split_documents(header_splits)

    embeddings = OllamaEmbeddings(model="qwen3-embedding:0.6b", base_url="http://localhost:11434")
    vectorstore = Chroma.from_documents(documents=splits, embedding=embeddings, persist_directory=chroma_dir)
    vector_retriever = vectorstore.as_retriever(search_kwargs={"k": 6})

    bm25_retriever = BM25Retriever.from_documents(splits)
    bm25_retriever.k = 6

    ensemble_retriever = EnsembleRetriever(retrievers=[vector_retriever, bm25_retriever], weights=[0.5, 0.5])

    reranker = CrossEncoder("BAAI/bge-reranker-base")


def rerank_docs(question, docs, top_n=4):
    pairs = [[question, doc.page_content] for doc in docs]
    scores = reranker.predict(pairs)
    scored_docs = list(zip(docs, scores))
    scored_docs.sort(key=lambda x: x[1], reverse=True)
    return [doc for doc, score in scored_docs[:top_n]]


def format_docs_with_debug(question):
    docs = ensemble_retriever.invoke(question)
    docs = rerank_docs(question, docs, top_n=4)
    return "\n\n---\n\n".join(f"[来源：{doc.metadata}]\n{doc.page_content}" for doc in docs)


def build_rag_chain():
    global llm, rag_chain
    
    prompt = ChatPromptTemplate.from_template("""
你是一个课程信息助手。请严格根据下方【参考资料】回答用户问题。

规则：
- 只能使用【参考资料】中出现的信息
- 如果资料中没有明确答案，请回答"根据已有资料无法确认"
- 不要编造或推测任何数字、名称

【参考资料】
{context}

【用户问题】
{question}

【回答】
""")
    
    llm = ChatOllama(model="qwen3:8b", base_url="http://localhost:11434", temperature=0)
    
    rag_chain = (
        {"context": RunnableLambda(format_docs_with_debug), "question": RunnablePassthrough()}
        | prompt
        | llm
        | StrOutputParser()
    )


def query_course(question: str) -> str:
    global rag_chain
    
    if rag_chain is None:
        try:
            load_rag_components()
            build_rag_chain()
        except Exception as e:
            return f"RAG初始化失败：{e}"
    
    try:
        answer = rag_chain.invoke(question)
        return answer
    except Exception as e:
        return f"查询失败：{e}"