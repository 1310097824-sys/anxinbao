"""接口层（表现层）—— 无 Session 版本。

与 router.py 的区别：
- 没有 get_product_service(session=Depends(get_session)) 这个依赖工厂；
- 不需要从 FastAPI 请求上下文拿 AsyncSession，直接实例化无参的 Service 即可调用。

路由挂 /api/v1/products-no-session，与原有接口共存，方便对照和灰度切换。
"""

from fastapi import APIRouter

from app.modules.product.schemas import ProductResponse
from app.modules.product.service_nosession import ProductServiceNoSession

router = APIRouter(
    prefix="/api/v1/products-no-session",
    tags=["产品相关接口（无Session版本）"],
)


@router.get("", response_model=list[ProductResponse])
async def list_product_no_session(category: str | None = None):
    """查询产品列表（无 Session 版本）：GET /api/v1/products-no-session?category=medical"""
    # Service 无参构造，不再需要 Depends(get_session) 注入
    service = ProductServiceNoSession()
    return await service.list_product(category)
