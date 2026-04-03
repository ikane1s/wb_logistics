PROBLEM_THRESHOLDS = {
    'stock': {
        'critical_days': 3,
        'warning_days': 7,
        'overstock_days': 60,
    },
    'return_rate': {
        'critical': 25.0,
        'warning': 15.0,
    },
    'acceptance_time': {
        'critical_hours': 72,
        'warning_hours': 48,
    },
    'delivery_time': {
        'critical_days': 7,
        'warning_days': 5,
    },
    'damage_rate': {
        'critical': 10.0,
        'warning': 5.0,
    },
    'turnover': {
        'zero_sales_days': 14,
        'low_sales_per_day': 0.5,
    },
    'supply_acceptance': {
        'partial_acceptance_rate': 80.0,
        'rejection_rate': 10.0,
    }
}
