from email_validator import EmailNotValidError, validate_email

from app.domain.exceptions import Fault


def address(value: str) -> str:
    try:
        result = validate_email(value.strip(), allow_smtputf8=False, check_deliverability=False)
        if result.ascii_email:
            return result.ascii_email
    except EmailNotValidError:
        pass
    raise Fault(422, "email", "Informe um e-mail válido.")
