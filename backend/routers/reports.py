from datetime import datetime, timedelta
from typing import Optional

import pandas as pd
from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from backend.config import PROBLEM_THRESHOLDS
from backend.database import get_db
from backend.services.problem_detector import ProblemDetector, ProblemType
from backend.services.report_generator import ReportGenerator
from backend.services.size_balance_manager import SizeAwareBalanceManager


router = APIRouter()


@router.get("/full-status")
async def full_status(
    date_from: Optional[str] = None, format: str = "json", db: Session = Depends(get_db)
):
    report_gen = ReportGenerator(db)
    dt = datetime.fromisoformat(date_from) if date_from else datetime.utcnow() - timedelta(days=30)
    df = report_gen.generate_full_status_report(dt)

    if format == "csv":
        return Response(
            content=df.to_csv(index=False),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=status_report.csv"},
        )
    if format == "html":
        return df.to_html(classes="table table-striped", index=False)
    return df.to_dict(orient="records")


@router.get("/full-status-with-alerts")
async def full_status_with_alerts(
    date_from: Optional[str] = None, db: Session = Depends(get_db)
):
    report_gen = ReportGenerator(db)
    detector = ProblemDetector(PROBLEM_THRESHOLDS)
    dt = datetime.fromisoformat(date_from) if date_from else datetime.utcnow() - timedelta(days=30)
    df = report_gen.generate_full_status_report(dt)
    records = df.to_dict(orient="records")

    enriched = []
    for rec in records:
        product_data = {
            "available_stock": rec.get("Доступно к продаже", 0),
            "days_of_stock": rec.get("Дней запаса", None),
            "sales_per_day": rec.get("Продажи в день", 0),
        }
        severity, msg = detector.analyze_product_stock(product_data)
        ret_rate = rec.get("Процент возвратов %", 0)
        ret_sev, ret_msg = detector.analyze_return_rate(ret_rate)

        if severity == "critical" or ret_sev == "critical":
            alert_level = "critical"
            alert_message = msg or ret_msg
            problem_type = (
                ProblemType.LOW_STOCK if severity == "critical" else ProblemType.HIGH_RETURN_RATE
            )
        elif severity == "warning" or ret_sev == "warning":
            alert_level = "warning"
            alert_message = msg or ret_msg
            problem_type = (
                ProblemType.LOW_STOCK if severity == "warning" else ProblemType.HIGH_RETURN_RATE
            )
        else:
            alert_level = "none"
            alert_message = None
            problem_type = None

        recommendations = (
            detector.generate_recommendations(problem_type, rec) if problem_type else []
        )
        enriched.append(
            {
                **rec,
                "alert_level": alert_level,
                "alert_message": alert_message,
                "recommendations": recommendations,
            }
        )
    return enriched


@router.get("/sizes-with-alerts/{nm_id}")
async def sizes_with_alerts(nm_id: int, db: Session = Depends(get_db)):
    manager = SizeAwareBalanceManager(db)
    detector = ProblemDetector(PROBLEM_THRESHOLDS)
    sizes_data = manager.get_size_performance_report(nm_id)
    enriched = []
    for size in sizes_data:
        severity, msg = detector.analyze_size_performance(size)
        problem_type = None
        if severity == "critical":
            if "остаток" in (msg or ""):
                problem_type = ProblemType.LOW_STOCK
            elif "возвратов" in (msg or ""):
                problem_type = ProblemType.HIGH_RETURN_RATE
            elif "продаж" in (msg or ""):
                problem_type = ProblemType.ZERO_SALES
        elif severity == "warning":
            if "остаток" in (msg or ""):
                problem_type = ProblemType.LOW_STOCK
            elif "возвратов" in (msg or ""):
                problem_type = ProblemType.HIGH_RETURN_RATE
            elif "низкие продажи" in (msg or ""):
                problem_type = ProblemType.LOW_TURNOVER

        recommendations = (
            detector.generate_recommendations(problem_type, size) if problem_type else []
        )
        enriched.append(
            {
                **size,
                "alert_level": severity,
                "alert_message": msg,
                "recommendations": recommendations,
            }
        )
    return enriched


@router.get("/warehouse-matrix")
async def warehouse_matrix(
    warehouse_id: Optional[int] = None, db: Session = Depends(get_db)
):
    from backend.services.status_tracking import StatusTrackingReport

    tracker = StatusTrackingReport(db, SizeAwareBalanceManager(db))
    df = tracker.generate_warehouse_status_matrix(warehouse_id)
    return df.to_dict(orient="records")


@router.get("/dashboard-stats")
async def dashboard_stats(db: Session = Depends(get_db)):
    report_gen = ReportGenerator(db)
    return {
        "total_products": report_gen.get_total_products_count(),
        "total_orders": report_gen.get_total_orders_count(),
        "total_sales_today": report_gen.get_today_sales(),
        "total_sales_week": report_gen.get_week_sales(),
        "total_sales_month": report_gen.get_month_sales(),
        "avg_delivery_time": report_gen.get_avg_delivery_time(),
        "return_rate": report_gen.get_return_rate(),
        "damage_rate": report_gen.get_damage_rate(),
    }
