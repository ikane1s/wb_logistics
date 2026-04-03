from typing import Dict, List


class WildberriesAPIClient:
    def __init__(self, api_token: str):
        self.api_token = api_token
        self.base_url = "https://api.wildberries.ru"

    def get_new_orders(self) -> List[Dict]:
        # Заглушка
        return []
