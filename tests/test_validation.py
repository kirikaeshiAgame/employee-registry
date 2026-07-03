from datetime import date, timedelta


def test_missing_required_fields_shows_errors(client):
    r = client.post(
        "/employees/new",
        data={"last_name": "", "first_name": "", "gender": "", "birth_date": ""},
    )
    assert r.status_code == 200
    assert "Поле обязательно" in r.text

    r2 = client.get("/employees")
    assert "Сотрудники не найдены" in r2.text


def test_birth_date_in_future_rejected(client):
    future = (date.today() + timedelta(days=1)).isoformat()
    r = client.post(
        "/employees/new",
        data={
            "last_name": "Тест",
            "first_name": "Тест",
            "gender": "M",
            "birth_date": future,
        },
    )
    assert r.status_code == 200
    assert "не может быть в будущем" in r.text


def test_invalid_phone_rejected(client):
    r = client.post(
        "/employees/new",
        data={
            "last_name": "Тест",
            "first_name": "Тест",
            "gender": "M",
            "birth_date": "2000-01-01",
            "phone": "abc",
        },
    )
    assert r.status_code == 200
    assert "Некорректный формат телефона" in r.text


def test_oversized_photo_rejected(client):
    big = b"0" * (201 * 1024)
    r = client.post(
        "/employees/new",
        data={
            "last_name": "Тест",
            "first_name": "Тест",
            "gender": "M",
            "birth_date": "2000-01-01",
        },
        files={"photo": ("big.jpg", big, "image/jpeg")},
    )
    assert r.status_code == 200
    assert "превышает" in r.text
