"""Payment Reference Numbers (PRNs).

A PRN is a 13-digit number that identifies *one invoice*. A student quotes it
at a bank, a mobile-money agent or an online channel; the channel validates
it and tells the university what was paid. The last digit is a Luhn check
digit, so a mistyped PRN is rejected before any money moves.
"""

import secrets
from datetime import date

PRN_LENGTH = 13


def luhn_check_digit(body):
    """Return the Luhn check digit (as a string) to append to the digit string ``body``."""
    total = 0
    for index, char in enumerate(reversed(body)):
        digit = int(char)
        if index % 2 == 0:  # these positions are doubled once the check digit is appended
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return str((10 - total % 10) % 10)


def is_valid_prn(prn):
    """Return True if ``prn`` is 13 digits with a correct check digit."""
    return (
        isinstance(prn, str) and len(prn) == PRN_LENGTH and prn.isdigit()
        and luhn_check_digit(prn[:-1]) == prn[-1]
    )


def generate_prn(today=None):
    """Return a new random PRN: two digits of year, ten random digits and a check digit.

    Uniqueness is guaranteed by the caller (the database column is unique and
    the caller retries on a clash).
    """
    today = today or date.today()
    body = f"{today.year % 100:02d}" + "".join(secrets.choice("0123456789") for _ in range(10))
    return body + luhn_check_digit(body)
