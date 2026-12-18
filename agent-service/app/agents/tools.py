"""保险客服 Agent 的统一工具。

按实训要求：整个 Agent 只注册这一个工具，让大模型通过填写工具中固定的
intent 枚举参数完成意图识别，工具内部再按 intent 分支调用 ProductService
的不同查询方法。
"""

from decimal import Decimal
from typing import Literal

from langchain.tools import tool
from fastapi.encoders import jsonable_encoder

from app.infra.database import AsyncSessionFactory
from app.modules.product.service import ProductService
from app.core.logging import get_logger

logger = get_logger(__name__)

# intent=1 的固定拒答文案：不访问数据库，直接返回
REJECT_MESSAGE = (
    "抱歉，我是安心保的保险客服助手，只能为您解答保险产品相关的问题，"
    "比如查询产品、按预算推荐产品等，其他问题我暂时无法回答哦～"
)

# 预算筛选时默认覆盖的险种（用户未指定险种时使用）
DEFAULT_CATEGORIES = ["medical", "critical_illness", "life", "accident"]


@tool
async def insurance_customer_service(
    intent: Literal[1, 2, 3],
    category: str | None = None,
    budget: Decimal | None = None,
):
    """安心保保险客服的统一服务工具，处理所有用户咨询。

    大模型先识别用户意图填写 intent，并从用户问句中提取业务参数，再调用本工具。
    工具内部按 intent 分支调用 ProductService 的不同查询方法。

    Args:
        intent: 意图编号，只能取以下三个值之一：
            1 - 用户问题与保险业务无关（闲聊、讲故事、问天气等），直接返回固定拒答文案；
            2 - 用户想查看平台的保险产品列表，调用产品列表查询方法；
            3 - 用户给出了预算、想按预算筛选或推荐产品，调用预算筛选产品方法。
        category: 用户问句中提到的险种，可选值：medical（医疗）、
            critical_illness（重疾）、life（人寿）、accident（意外）。
            用户没提到就留空。intent=2 时可用来只列出某险种产品，intent=3 时用来筛选险种。
        budget: 用户问句中提到的预算金额（数字，单位元），例如"预算两万元"填 20000。
            只有 intent=3 时才需要填。
    """
    # 兼容模型偶尔把枚举填成字符串的情况
    intent = int(intent)

    # intent=1：固定拒答文案，直接返回，不访问数据库
    if intent == 1:
        logger.info("intent=1，返回固定拒答文案，不访问数据库")
        return REJECT_MESSAGE

    # intent=2 / 3：访问数据库，按 intent 分支调用 ProductService 的不同方法
    async with AsyncSessionFactory() as session:
        service = ProductService(session)

        if intent == 2:
            # 产品列表查询方法：category 为空则列出全部上架产品
            logger.info(f"intent=2，查询产品列表，category={category}")
            products = await service.list_product(category)
        else:
            # 预算筛选产品方法：按预算上限 + 险种筛选
            categories = [category] if category else DEFAULT_CATEGORIES
            logger.info(f"intent=3，预算筛选产品，category={category}, budget={budget}")
            products = await service.list_candidates(
                categories=categories,
                premium_min=budget,
                limit_per_category=5,
            )

        return jsonable_encoder(products)
