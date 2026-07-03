import math

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.models import Employee, Gender
from app.schemas import EmployeeFormData
from app.utils.age import age_lower_birthdate, age_upper_birthdate

PAGE_SIZE = 10


def list_employees(
    db: Session,
    q: str | None = None,
    genders: list[Gender] | None = None,
    age_from: int | None = None,
    age_to: int | None = None,
    page: int = 1,
) -> tuple[list[Employee], int, int]:
    conditions = []

    if q:
        q = q.strip()
    if q:
        text_cond = or_(
            Employee.last_name.ilike(f"%{q}%"),
            Employee.first_name.ilike(f"%{q}%"),
            Employee.middle_name.ilike(f"%{q}%"),
            Employee.phone.ilike(f"%{q}%"),
        )
        if q.isdigit():
            n = int(q)
            text_cond = or_(
                text_cond,
                and_(
                    Employee.birth_date > age_lower_birthdate(n + 1),
                    Employee.birth_date <= age_upper_birthdate(n),
                ),
            )
        conditions.append(text_cond)

    if genders:
        conditions.append(Employee.gender.in_(genders))

    if age_from is not None:
        conditions.append(Employee.birth_date <= age_upper_birthdate(age_from))
    if age_to is not None:
        conditions.append(Employee.birth_date > age_lower_birthdate(age_to + 1))

    stmt = select(Employee).where(*conditions).order_by(Employee.id)

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    total_pages = max(1, math.ceil(total / PAGE_SIZE))
    page = max(1, min(page, total_pages))

    rows = db.scalars(
        stmt.offset((page - 1) * PAGE_SIZE).limit(PAGE_SIZE)
    ).all()

    return list(rows), total, total_pages


def get_employee(db: Session, employee_id: int) -> Employee | None:
    return db.get(Employee, employee_id)


def create_employee(
    db: Session, data: EmployeeFormData, photo_path: str | None
) -> Employee:
    employee = Employee(
        last_name=data.last_name,
        first_name=data.first_name,
        middle_name=data.middle_name,
        phone=data.phone,
        birth_date=data.birth_date,
        gender=data.gender,
        photo_path=photo_path,
    )
    db.add(employee)
    db.commit()
    db.refresh(employee)
    return employee


def update_employee(
    db: Session,
    employee: Employee,
    data: EmployeeFormData,
    photo_path: str | None,
    replace_photo: bool,
) -> Employee:
    employee.last_name = data.last_name
    employee.first_name = data.first_name
    employee.middle_name = data.middle_name
    employee.phone = data.phone
    employee.birth_date = data.birth_date
    employee.gender = data.gender
    if replace_photo:
        employee.photo_path = photo_path
    db.commit()
    db.refresh(employee)
    return employee


def delete_employee(db: Session, employee: Employee) -> None:
    db.delete(employee)
    db.commit()
