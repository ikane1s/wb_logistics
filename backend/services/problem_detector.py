from enum import Enum
from typing import List, Optional, Tuple


class ProblemSeverity(Enum):
    NONE = "none"
    WARNING = "warning"
    CRITICAL = "critical"


class ProblemType(Enum):
    LOW_STOCK = "low_stock"
    OVERSTOCK = "overstock"
    HIGH_RETURN_RATE = "high_return_rate"
    SLOW_DELIVERY = "slow_delivery"
    LONG_ACCEPTANCE = "long_acceptance"
    HIGH_DAMAGE_RATE = "high_damage_rate"
    ZERO_SALES = "zero_sales"
    LOW_TURNOVER = "low_turnover"


class ProblemDetector:
    def __init__(self, thresholds: dict):
        self.thresholds = thresholds

    def analyze_product_stock(self, product_data: dict) -> Tuple[str, Optional[str]]:
        days = product_data.get("days_of_stock")
        if days is None:
            return "none", None
        if days < self.thresholds["stock"]["critical_days"]:
            return (
                "critical",
                f"Остаток менее {self.thresholds['stock']['critical_days']} дней. Срочно пополните склад!",
            )
        if days < self.thresholds["stock"]["warning_days"]:
            return (
                "warning",
                f"Остаток всего {days} дней. Рекомендуется заказать поставку.",
            )
        if days > self.thresholds["stock"]["overstock_days"]:
            return (
                "warning",
                f"Товар хранится более {self.thresholds['stock']['overstock_days']} дней. Запустите промо.",
            )
        return "none", None

    def analyze_return_rate(
        self, return_rate: float, size_name: str = None
    ) -> Tuple[str, Optional[str]]:
        if return_rate >= self.thresholds["return_rate"]["critical"]:
            msg = f"Критический процент возвратов: {return_rate:.1f}%"
            if size_name:
                msg += f" для размера {size_name}"
            return "critical", msg
        if return_rate >= self.thresholds["return_rate"]["warning"]:
            msg = f"Высокий процент возвратов: {return_rate:.1f}%"
            if size_name:
                msg += f" для размера {size_name}"
            return "warning", msg
        return "none", None

    def analyze_size_performance(self, size_data: dict) -> Tuple[str, Optional[str]]:
        ret_rate = size_data.get("return_rate", 0)
        severity, msg = self.analyze_return_rate(ret_rate, size_data.get("size_name"))
        if severity != "none":
            return severity, msg

        days = size_data.get("days_of_stock")
        if days is not None and days < self.thresholds["stock"]["critical_days"]:
            return (
                "critical",
                f"Размер {size_data['size_name']}: остаток менее {days} дней. Срочный заказ!",
            )
        if days is not None and days < self.thresholds["stock"]["warning_days"]:
            return (
                "warning",
                f"Размер {size_data['size_name']}: остаток {days} дней. Скоро закончится.",
            )

        sales = size_data.get("sales_per_day", 0)
        if sales < self.thresholds["turnover"]["low_sales_per_day"] and sales > 0:
            return (
                "warning",
                f"Размер {size_data['size_name']}: низкие продажи ({sales} шт/день). Снизьте цену.",
            )
        if sales == 0 and size_data.get("current_stock", 0) > 0:
            return (
                "critical",
                "Размер {name}: нет продаж более 14 дней. Срочные меры!".format(
                    name=size_data["size_name"]
                ),
            )
        return "none", None

    def generate_recommendations(self, problem_type: ProblemType, context: dict) -> List[str]:
        if problem_type == ProblemType.LOW_STOCK:
            return [
                "Срочно создайте новую поставку на склад WB",
                "Увеличьте страховой запас на 30%",
            ]
        if problem_type == ProblemType.HIGH_RETURN_RATE:
            return [
                "Проверьте соответствие размерной сетки",
                "Добавьте более детальные фото",
                "Проверьте качество упаковки",
            ]
        if problem_type == ProblemType.ZERO_SALES:
            return [
                "Проверьте видимость карточки в поиске",
                "Снизьте цену до уровня конкурентов",
                "Запустите рекламную кампанию",
            ]
        if problem_type == ProblemType.LOW_TURNOVER:
            return [
                "Сделайте скидку 10-15% на 2 недели",
                "Добавьте товар в акцию 'Совместные покупки'",
            ]
        return []
