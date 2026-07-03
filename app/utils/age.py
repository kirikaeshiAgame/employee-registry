from datetime import date


def compute_age(birth_date: date, today: date | None = None) -> int:
    today = today or date.today()
    had_birthday_this_year = (today.month, today.day) >= (
        birth_date.month,
        birth_date.day,
    )
    return today.year - birth_date.year - (0 if had_birthday_this_year else 1)


def _year_shifted(base: date, years: int) -> date:
    try:
        return base.replace(year=base.year - years)
    except ValueError:
        # base is Feb 29 and the shifted year isn't a leap year
        return base.replace(month=2, day=28, year=base.year - years)


def age_upper_birthdate(n: int) -> date:
    """Latest birth_date (inclusive) for which age >= n today.

    Used as: Employee.birth_date <= age_upper_birthdate(age_from)
    """
    return _year_shifted(date.today(), n)


def age_lower_birthdate(n: int) -> date:
    """Same boundary formula, used as an exclusive lower bound for age < n.

    Used as: Employee.birth_date > age_lower_birthdate(age_to + 1)
    """
    return _year_shifted(date.today(), n)
