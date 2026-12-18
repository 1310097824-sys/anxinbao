"""保险客服 Agent（单工具意图分发版）。

按实训要求：
    只注册 1 个统一工具 insurance_customer_service，让大模型通过填写工具中
    固定的 intent 枚举参数完成意图识别，工具内部再按 intent 分支调用
    ProductService 的不同查询方法。
"""

from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langgraph.graph.state import CompiledStateGraph

from app.core.config import settings
from app.core.logging import get_logger
from .tools import insurance_customer_service

logger = get_logger(__name__)

SYSTEM_PROMPT = """
你是"安心保"保险商城的智能客服助手。

你只有一个可用的工具：insurance_customer_service。处理每一条用户消息时，
必须先判断意图、提取参数，然后调用这个工具，最后根据工具返回的内容回复用户。

【第一步：识别意图，确定 intent 参数（只能填 1、2、3 中的一个整数）】
- intent=1：用户的问题与保险业务无关（如闲聊、讲故事、讲笑话、问天气、问数学题等），
  或者要求你做保险产品咨询以外的事情。此时工具会直接返回固定拒答文案。
- intent=2：用户想查看、列出平台的保险产品（如"列出所有保险产品""有哪些重疾险"），
  但没有明确的预算筛选条件。此时工具会调用产品列表查询方法。
- intent=3：用户给出了明确的预算，希望按预算筛选或推荐保险产品
  （如"预算两万元，想买人寿保险，请推荐合适的产品"）。此时工具会调用预算筛选产品方法。

【第二步：提取业务参数，一起传给工具】
- category：用户提到的险种，只能是以下值之一——
  medical（医疗险）、critical_illness（重疾险）、life（人寿险）、accident（意外险）。
  用户没提到险种就留空（None）。
- budget：用户提到的预算金额，填纯数字、单位为元。例如"预算两万元"填 20000，
  "预算每年5000元"填 5000。只有 intent=3 时才填，其余情况留空（None）。
  用户没有给出预算时不要臆造。

【第三步：调用工具并回复】
- 工具返回固定拒答文案（intent=1）时，用友好自然的语气把文案回复给用户。
- 工具返回产品列表（intent=2/3）时，把每个产品的名称、险种、保险公司、
  保费区间、产品亮点等用清晰易懂的语言介绍给用户；有多个产品时分点列出。
  如果返回空列表，就如实告知暂没有符合条件的产品。

注意：
1. 每条用户消息都必须调用 insurance_customer_service 工具，不要自己在没有工具返回的情况下
   编造保险产品或答复业务问题。
2. 只调用这一个工具，不要使用其他工具。
3. 回复语言用中文，简洁、专业、友好。
""".strip()


async def init_insurance_agent(checkpointer) -> CompiledStateGraph:
    """构建并返回保险客服 Agent（单工具意图分发）。

    checkpointer 由 main.py 注入，用于多轮会话记忆；返回 CompiledStateGraph，
    与现有 ChatService 的 astream_events 调用方式完全兼容。
    """
    # 1.初始化模型
    model = init_chat_model(
        model=settings.llm.chat_model,
        api_key=settings.llm.api_key,
        extra_body={"thinking": {"type": "disabled"}},
    )

    # 2.创建 Agent：只绑定 1 个统一工具，由工具内 intent 分支完成业务分发
    agent = create_agent(
        model=model,
        tools=[insurance_customer_service],
        checkpointer=checkpointer,
        system_prompt=SYSTEM_PROMPT,
    )

    logger.info("保险客服 Agent（单工具意图分发）初始化完毕~✅️")
    return agent
