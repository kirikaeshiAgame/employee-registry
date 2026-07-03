import re
import struct
import zlib


def _make_png() -> bytes:
    def chunk(tag: bytes, data: bytes) -> bytes:
        c = tag + data
        return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c))

    sig = b"\x89PNG\r\n\x1a\n"
    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    idat = zlib.compress(b"\x00\xff\x00\x00")
    return sig + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


def test_create_edit_delete_flow(client):
    r = client.get("/employees/new")
    assert r.status_code == 200

    r = client.post(
        "/employees/new",
        data={
            "last_name": "Иванов",
            "first_name": "Пётр",
            "middle_name": "Петрович",
            "phone": "+79251234567",
            "birth_date": "2000-01-01",
            "gender": "M",
        },
        follow_redirects=False,
    )
    assert r.status_code == 303
    assert r.headers["location"] == "/employees"

    r = client.get("/employees")
    assert "Иванов" in r.text

    match = re.search(r"/employees/(\d+)/edit", r.text)
    assert match
    employee_id = match.group(1)

    r = client.get(f"/employees/{employee_id}/edit")
    assert r.status_code == 200
    assert 'value="Иванов"' in r.text

    r = client.post(
        f"/employees/{employee_id}/edit",
        data={
            "last_name": "Иванов",
            "first_name": "Пётр",
            "middle_name": "Петрович",
            "phone": "+79250000000",
            "birth_date": "2000-01-01",
            "gender": "M",
        },
        follow_redirects=False,
    )
    assert r.status_code == 303

    r = client.get("/employees")
    assert "+79250000000" in r.text

    r = client.post(f"/employees/{employee_id}/delete", follow_redirects=False)
    assert r.status_code == 303

    r = client.get("/employees")
    assert "Иванов" not in r.text


def test_edit_nonexistent_employee_404(client):
    assert client.get("/employees/999/edit").status_code == 404


def test_delete_nonexistent_employee_404(client):
    assert client.post("/employees/999/delete").status_code == 404


def test_photo_upload_and_serving(client):
    png = _make_png()
    r = client.post(
        "/employees/new",
        data={
            "last_name": "Фото",
            "first_name": "Тест",
            "gender": "M",
            "birth_date": "1995-05-05",
        },
        files={"photo": ("a.png", png, "image/png")},
        follow_redirects=False,
    )
    assert r.status_code == 303

    r = client.get("/employees")
    match = re.search(r"/media/[a-f0-9]+\.png", r.text)
    assert match

    r2 = client.get(match.group(0))
    assert r2.status_code == 200
    assert r2.content == png
