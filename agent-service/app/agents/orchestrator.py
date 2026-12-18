"""Agent 编排入口。

按实训要求，系统改为「单工具意图分发」架构：
    Agent 只注册 1 个统一工具 insurance_customer_service，由大模型填写 intent
    枚举参数完成意图识别，工具内部再按 intent 分支调用 ProductService。

原多工作流路由（意图路由节点 / 理赔节点 / 闲聊节点等）已不再使用，
这里保留 init_insurance_agent 作为唯一入口，签名不变，main.py 与前端无需改动。
"""

from .insurance_advisor import init_insurance_agent as _init_agent


async def init_insurance_agent(checkpointer):
    """构建保险客服 Agent（单工具意图分发），checkpointer 由 main.py 注入。"""
    return await _init_agent(checkpointer)
