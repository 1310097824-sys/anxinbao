"""业务逻辑层 —— 无 Session 版本。

与 service.py 的区别：构造函数不再接收 AsyncSession，也不再把 session 透传给
Repository；业务层只关心业务规则，完全不感知数据库会话从哪来。
"""

from app.modules.product.models import Product
from app.modules.product.repository_nosession import ProductRepositoryNoSession


class ProductServiceNoSession:
    """产品业务逻辑（无 Session 参数）"""

    def __init__(self):
        # 依赖的是"无 Session 版本"的 Repository，它自己管会话
        self.repository = ProductRepositoryNoSession()

    async def list_product(
        self,
        category: str | None = None,
    ) -> list[Product]:
        # 业务规则：只查上架产品、按 id 升序——具体过滤条件在 Repository 里组装
        # 这里可以继续叠加业务校验（如 category 白名单），不需要碰 session
        return await self.repository.query_by_category(category)
