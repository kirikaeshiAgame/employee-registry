from datetime import date

from app.crud import create_employee, list_employees
from app.models import Gender
from app.schemas import EmployeeFormData
from app.utils.age import compute_age


def _make(db, **kwargs):
    defaults = dict(
        last_name="Иванов",
        first_name="Иван",
        middle_name=None,
        phone=None,
        birth_date=date(2000, 1, 1),
        gender=Gender.MALE,
    )
    defaults.update(kwargs)
    data = EmployeeFormData(**defaults)
    return create_employee(db, data, photo_path=None)


def test_compute_age_before_and_after_birthday():
    today = date(2024, 6, 15)
    assert compute_age(date(2000, 6, 14), today) == 24
    assert compute_age(date(2000, 6, 15), today) == 24
    assert compute_age(date(2000, 6, 16), today) == 23


def test_search_by_last_name(db_session):
    _make(db_session, last_name="Иванов", first_name="Пётр")
    _make(db_session, last_name="Петров", first_name="Иван")

    rows, total, _ = list_employees(db_session, q="Иванов")
    assert total == 1
    assert rows[0].last_name == "Иванов"


def test_search_by_age_number(db_session):
    today = date.today()
    _make(db_session, last_name="A", birth_date=today.replace(year=today.year - 19))
    _make(db_session, last_name="B", birth_date=today.replace(year=today.year - 30))

    rows, total, _ = list_employees(db_session, q="19")
    assert total == 1
    assert rows[0].last_name == "A"


def test_gender_filter_empty_means_all(db_session):
    _make(db_session, gender=Gender.MALE)
    _make(db_session, gender=Gender.FEMALE)

    _, total, _ = list_employees(db_session, genders=[])
    assert total == 2


def test_gender_filter_subset(db_session):
    _make(db_session, gender=Gender.MALE)
    _make(db_session, gender=Gender.FEMALE)

    rows, total, _ = list_employees(db_session, genders=[Gender.FEMALE])
    assert total == 1
    assert rows[0].gender == Gender.FEMALE


def test_age_range_filter(db_session):
    today = date.today()
    _make(db_session, last_name="Young", birth_date=today.replace(year=today.year - 18))
    _make(db_session, last_name="Old", birth_date=today.replace(year=today.year - 40))

    rows, total, _ = list_employees(db_session, age_from=30, age_to=50)
    assert total == 1
    assert rows[0].last_name == "Old"


def test_pagination(db_session):
    today = date.today()
    for i in range(15):
        _make(
            db_session,
            last_name=f"Employee{i}",
            birth_date=today.replace(year=today.year - 25),
        )

    rows, total, total_pages = list_employees(db_session, page=1)
    assert total == 15
    assert total_pages == 2
    assert len(rows) == 10

    rows2, _, _ = list_employees(db_session, page=2)
    assert len(rows2) == 5
