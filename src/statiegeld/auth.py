from sqladmin.authentication import AuthenticationBackend
from starlette.requests import Request
from starlette.responses import RedirectResponse

from statiegeld.config import ADMIN_AUTH_ENABLED, ADMIN_PASSWORD, ADMIN_USERNAME


class AdminAuth(AuthenticationBackend):
    auth_enabled = ADMIN_AUTH_ENABLED

    async def login(self, request: Request) -> bool:
        if not ADMIN_AUTH_ENABLED:
            return True

        form = await request.form()
        username = form.get("username")
        password = form.get("password")

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            request.session.update({"authenticated": True})
            return True
        return False

    async def logout(self, request: Request) -> bool:
        request.session.clear()
        return True

    async def authenticate(self, request: Request) -> RedirectResponse | bool:
        if not ADMIN_AUTH_ENABLED:
            return True
        if request.session.get("authenticated"):
            return True
        return RedirectResponse(request.url_for("admin:login"), status_code=302)
