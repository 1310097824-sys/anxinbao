"""数据访问层 —— 无 Session 版本。

与 repository.py 的区别：
- 有 Session 版本：构造函数接收外部注入的 AsyncSession，会话生命周期由 FastAPI 的依赖
  get_session() 管理（一个请求一个会话）。
- 无 Session 版本：构造函数不接收任何 session，每个查询方法内部用 AsyncSessionFactory()
  自行开启会话，with 块退出即关闭归还连接池（一次查询一个会话）。

适用场景：Agent 工具函数、后台脚本、定时任务等没有 HTTP 请求上下文、
拿不到 FastAPI 依赖注入的地方。
"""

from sqlalchemy import select

from app.infra.database import AsyncSessionFactory
from app.modules.product.models import Product


class ProductRepositoryNoSession:
    """产品数据访问（会话自管理，无需外部传入）"""

    async def query_by_category(
        self,
        category: str | None = None,
    ) -> list[Product]:
        # 1.动态组装查询条件：只展示上架产品，可选按险种筛选
        conditions = [Product.status == "active"]
        if category:
            conditions.append(Product.category == category)

        # 2.自己开启会话 —— 这是"无 Session 版本"的核心
        async with AsyncSessionFactory() as session:
            result = await session.scalars(
                select(Product)
                .where(*conditions)
                .order_by(Product.id.asc())
            )
            # 3.在会话关闭前把结果取成 list（ ORM 对象属性已加载，关闭后可安全使用）
            return list(result.all())
