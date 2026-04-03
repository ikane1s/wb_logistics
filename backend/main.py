from datetime import datetime

from fastapi import Depends, FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from backend.database import engine, get_db
from backend.models import Base
from backend.routers import orders, products, reports, sizes


Base.metadata.create_all(bind=engine)


app = FastAPI(title="WB Logistics Tracker", version="1.0.0")


app.mount("/static", StaticFiles(directory="frontend/static"), name="static")
templates = Jinja2Templates(directory="frontend/templates")


app.include_router(products.router, prefix="/api/products", tags=["products"])
app.include_router(orders.router, prefix="/api/orders", tags=["orders"])
app.include_router(reports.router, prefix="/api/reports", tags=["reports"])
app.include_router(sizes.router, prefix="/api/sizes", tags=["sizes"])


@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request, db: Session = Depends(get_db)):
    from backend.services.report_generator import ReportGenerator

    report_gen = ReportGenerator(db)
    stats = {
        "total_products": report_gen.get_total_products_count(),
        "total_orders": report_gen.get_total_orders_count(),
        "total_sales_today": report_gen.get_today_sales(),
        "avg_delivery_time": report_gen.get_avg_delivery_time(),
    }
    recent_orders = report_gen.get_recent_orders(limit=10)
    warehouse_performance = report_gen.get_warehouse_performance()
    status_distribution = report_gen.get_status_distribution()
    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "stats": stats,
            "recent_orders": recent_orders,
            "warehouse_performance": warehouse_performance,
            "status_distribution": status_distribution,
            "current_time": datetime.utcnow(),
        },
    )


@app.get("/products", response_class=HTMLResponse)
async def products_page(request: Request):
    return templates.TemplateResponse("products.html", {"request": request})


@app.get("/products/sizes", response_class=HTMLResponse)
async def product_sizes_page(request: Request, nm_id: int):
    return templates.TemplateResponse(
        "product_sizes.html", {"request": request, "nm_id": nm_id}
    )


@app.get("/size-analytics", response_class=HTMLResponse)
async def size_analytics_page(request: Request):
    return templates.TemplateResponse("size_analytics.html", {"request": request})


@app.get("/reports", response_class=HTMLResponse)
async def reports_page(request: Request):
    return templates.TemplateResponse("reports.html", {"request": request})


@app.get("/orders/{order_id}", response_class=HTMLResponse)
async def order_details_page(
    request: Request, order_id: str, db: Session = Depends(get_db)
):
    from backend.models import Order

    order = db.query(Order).filter(Order.order_id == order_id).first()
    return templates.TemplateResponse(
        "order_details.html", {"request": request, "order": order}
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
