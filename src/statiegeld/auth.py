from secrets import compare_digest

from sqladmin.authentication import AuthenticationBackend
from starlette.requests import Request
from starlette.responses import RedirectResponse

from statiegeld.config import Settings


def secure_equals(given: object, expected: str) -> bool:
    return isinstance(given, str) and compare_digest(given.encode(), expected.encode())


class AdminAuth(AuthenticationBackend):
    """Only installed when admin credentials are configured; see `admin_auth_enabled`."""

    def __init__(self, settings: Settings) -> None:
        super().__init__(
            secret_key=settings.secret_key.get_secret_value(),
            same_site="strict",
            max_age=8 * 60 * 60,
        )
        self._username = settings.admin_username
        self._password = settings.admin_password.get_secret_value()

    async def login(self, request: Request) -> bool:
        form = await request.form()
        # Evaluate both comparisons so the response time doesn't reveal which one failed.
        username_ok = secure_equals(form.get("username"), self._username)
        password_ok = secure_equals(form.get("password"), self._password)
        if not (username_ok and password_ok):
            return False
        request.session.clear()
        request.session["authenticated"] = True
        return True

    async def logout(self, request: Request) -> bool:
        request.session.clear()
        return True

    async def authenticate(self, request: Request) -> RedirectResponse | bool:
        if request.session.get("authenticated"):
            return True
        return RedirectResponse(request.url_for("admin:login"), status_code=302)
