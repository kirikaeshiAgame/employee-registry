from datetime import date
from urllib.parse import urlencode

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Request,
    UploadFile,
)
from fastapi.responses import RedirectResponse
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app import crud
from app.database import get_db
from app.models import Gender
from app.schemas import EmployeeFormData
from app.templates import templates
from app.utils.photos import PhotoValidationError, delete_photo, save_photo

router = APIRouter(prefix="/employees", tags=["employees"])


def _parse_genders(values: list[str]) -> list[Gender]:
    result = []
    for v in values:
        try:
            result.append(Gender(v))
        except ValueError:
            continue
    return result


def _parse_optional_int(value: str | None) -> int | None:
    if value is None or value.strip() == "":
        return None
    try:
        return int(value)
    except ValueError:
        return None


@router.get("")
def list_employees(
    request: Request,
    q: str | None = None,
    gender: list[str] = Query([]),
    age_from: str | None = None,
    age_to: str | None = None,
    page: int = 1,
    db: Session = Depends(get_db),
):
    gender = gender or []
    genders = _parse_genders(gender)
    employees, total, total_pages = crud.list_employees(
        db,
        q=q,
        genders=genders,
        age_from=_parse_optional_int(age_from),
        age_to=_parse_optional_int(age_to),
        page=page,
    )
    base_qs = urlencode(
        [(k, v) for k, v in request.query_params.multi_items() if k != "page"]
    )
    return templates.TemplateResponse(
        request,
        "employees/list.html",
        {
            "employees": employees,
            "total": total,
            "total_pages": total_pages,
            "page": max(1, min(page, total_pages)),
            "q": q or "",
            "selected_genders": gender,
            "age_from": age_from or "",
            "age_to": age_to or "",
            "genders": list(Gender),
            "base_qs": base_qs,
        },
    )


def _form_context(
    request: Request,
    *,
    employee=None,
    values: dict | None = None,
    errors: dict | None = None,
):
    return {
        "request": request,
        "employee": employee,
        "values": values or {},
        "errors": errors or {},
        "genders": list(Gender),
        "today_iso": date.today().isoformat(),
    }


@router.get("/new")
def new_employee_form(request: Request):
    return templates.TemplateResponse(
        request, "employees/form.html", _form_context(request)
    )


def _build_form_data(
    last_name: str,
    first_name: str,
    middle_name: str,
    phone: str,
    birth_date: str,
    gender: str,
) -> tuple[EmployeeFormData | None, dict[str, str]]:
    errors: dict[str, str] = {}

    parsed_birth_date: date | None = None
    if not birth_date:
        errors["birth_date"] = "Поле обязательно для заполнения"
    else:
        try:
            parsed_birth_date = date.fromisoformat(birth_date)
        except ValueError:
            errors["birth_date"] = "Некорректная дата"

    parsed_gender: Gender | None = None
    if not gender:
        errors["gender"] = "Поле обязательно для заполнения"
    else:
        try:
            parsed_gender = Gender(gender)
        except ValueError:
            errors["gender"] = "Выберите пол"

    # Validate the remaining fields via Pydantic regardless, using placeholder
    # valid values for birth_date/gender if those already failed above, so
    # last_name/first_name/phone errors are still reported in the same pass.
    try:
        data = EmployeeFormData(
            last_name=last_name,
            first_name=first_name,
            middle_name=middle_name or None,
            phone=phone or None,
            birth_date=parsed_birth_date or date.today(),
            gender=parsed_gender or Gender.MALE,
        )
    except ValidationError as exc:
        for err in exc.errors():
            field = err["loc"][0]
            errors.setdefault(field, err["msg"])
        return None, errors

    if errors:
        return None, errors

    return data, {}


@router.post("/new")
async def create_employee(
    request: Request,
    last_name: str = Form(""),
    first_name: str = Form(""),
    middle_name: str = Form(""),
    phone: str = Form(""),
    birth_date: str = Form(""),
    gender: str = Form(""),
    photo: UploadFile | None = File(None),
    db: Session = Depends(get_db),
):
    submitted = {
        "last_name": last_name,
        "first_name": first_name,
        "middle_name": middle_name,
        "phone": phone,
        "birth_date": birth_date,
        "gender": gender,
    }
    data, errors = _build_form_data(
        last_name, first_name, middle_name, phone, birth_date, gender
    )

    photo_path: str | None = None
    if photo is not None and photo.filename:
        try:
            photo_path = save_photo(photo)
        except PhotoValidationError as exc:
            errors["photo"] = str(exc)

    if errors:
        return templates.TemplateResponse(
            request,
            "employees/form.html",
            _form_context(request, values=submitted, errors=errors),
            status_code=200,
        )

    crud.create_employee(db, data, photo_path)
    return RedirectResponse(url="/employees", status_code=303)


@router.get("/{employee_id}/edit")
def edit_employee_form(employee_id: int, request: Request, db: Session = Depends(get_db)):
    employee = crud.get_employee(db, employee_id)
    if employee is None:
        raise HTTPException(status_code=404, detail="Сотрудник не найден")
    values = {
        "last_name": employee.last_name,
        "first_name": employee.first_name,
        "middle_name": employee.middle_name or "",
        "phone": employee.phone or "",
        "birth_date": employee.birth_date.isoformat(),
        "gender": employee.gender.value,
    }
    return templates.TemplateResponse(
        request,
        "employees/form.html",
        _form_context(request, employee=employee, values=values),
    )


@router.post("/{employee_id}/edit")
async def update_employee(
    employee_id: int,
    request: Request,
    last_name: str = Form(""),
    first_name: str = Form(""),
    middle_name: str = Form(""),
    phone: str = Form(""),
    birth_date: str = Form(""),
    gender: str = Form(""),
    photo: UploadFile | None = File(None),
    db: Session = Depends(get_db),
):
    employee = crud.get_employee(db, employee_id)
    if employee is None:
        raise HTTPException(status_code=404, detail="Сотрудник не найден")

    submitted = {
        "last_name": last_name,
        "first_name": first_name,
        "middle_name": middle_name,
        "phone": phone,
        "birth_date": birth_date,
        "gender": gender,
    }
    data, errors = _build_form_data(
        last_name, first_name, middle_name, phone, birth_date, gender
    )

    new_photo_path: str | None = None
    replace_photo = False
    if photo is not None and photo.filename:
        try:
            new_photo_path = save_photo(photo)
            replace_photo = True
        except PhotoValidationError as exc:
            errors["photo"] = str(exc)

    if errors:
        return templates.TemplateResponse(
            request,
            "employees/form.html",
            _form_context(request, employee=employee, values=submitted, errors=errors),
            status_code=200,
        )

    if replace_photo:
        delete_photo(employee.photo_path)

    crud.update_employee(db, employee, data, new_photo_path, replace_photo)
    return RedirectResponse(url="/employees", status_code=303)


@router.post("/{employee_id}/delete")
def delete_employee(employee_id: int, request: Request, db: Session = Depends(get_db)):
    employee = crud.get_employee(db, employee_id)
    if employee is None:
        raise HTTPException(status_code=404, detail="Сотрудник не найден")

    delete_photo(employee.photo_path)
    crud.delete_employee(db, employee)

    referer = request.headers.get("referer")
    if referer and request.base_url.hostname in referer:
        return RedirectResponse(url=referer, status_code=303)
    return RedirectResponse(url="/employees", status_code=303)
