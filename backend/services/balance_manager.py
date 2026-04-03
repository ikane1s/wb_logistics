from sqlalchemy.orm import Session


class BalanceManager:
    def __init__(self, session: Session):
        self.session = session
        # Здесь можно разместить общие методы, но мы используем SizeAwareBalanceManager
