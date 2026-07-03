"""Seed the database with the two example employees shown in the mockup."""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import Base, SessionLocal, engine
from app.models import Employee, Gender

EXAMPLES = [
    dict(
        last_name="Иванов",
        first_name="Пётр",
        middle_name="Петрович",
        phone="+79254455667",
        # Jan 1 guarantees the birthday has already occurred this year, so the
        # displayed age is always exactly 19 regardless of today's date.
        birth_date=date(date.today().year - 19, 1, 1),
        gender=Gender.MALE,
    ),
    dict(
        last_name="Петров",
        first_name="Пётр",
        middle_name="Олегович",
        phone="+79254455667",
        birth_date=date(date.today().year - 25, 1, 1),
        gender=Gender.FEMALE,
    ),
]


def main() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(Employee).count() > 0:
            print("В базе уже есть сотрудники, пропускаю сидирование.")
            return
        for data in EXAMPLES:
            db.add(Employee(**data))
        db.commit()
        print(f"Добавлено {len(EXAMPLES)} сотрудников.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
