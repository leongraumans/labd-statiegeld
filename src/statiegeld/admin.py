"""SQLAdmin panel mounted at /admin."""

from fastapi import FastAPI
from sqladmin import Admin, BaseView, ModelView, expose
from sqladmin.filters import StaticValuesFilter
from sqlalchemy import Engine
from starlette.requests import Request
from starlette.responses import RedirectResponse
from wtforms.validators import Regexp

from statiegeld.auth import AdminAuth
from statiegeld.config import Settings
from statiegeld.models import Product, ProductType, Scan
from statiegeld.models import Session as ScanSession
from statiegeld.schemas import BARCODE_PATTERN


class ProductAdmin(ModelView, model=Product):
    column_list = [Product.id, Product.barcode, Product.name, Product.type]
    column_searchable_list = [Product.barcode, Product.name]
    column_default_sort = (Product.id, True)
    column_filters = [
        StaticValuesFilter(Product.type, [(t.name, t.name.title()) for t in ProductType])
    ]
    form_args = {"barcode": {"validators": [Regexp(BARCODE_PATTERN, message="6-14 digits")]}}
    page_size = 50
    icon = "fa-solid fa-wine-bottle"


class SessionAdmin(ModelView, model=ScanSession):
    column_list = [
        ScanSession.id,
        ScanSession.started_at,
        ScanSession.closed_at,
        ScanSession.is_active,
    ]
    column_default_sort = (ScanSession.id, True)
    page_size = 50
    icon = "fa-solid fa-database"


class ScanAdmin(ModelView, model=Scan):
    column_list = [Scan.id, Scan.session_id, Scan.product, Scan.scanned_at]
    column_default_sort = (Scan.id, True)
    page_size = 50
    icon = "fa-solid fa-barcode"


class HomeLink(BaseView):
    name = "Home"
    icon = "fa-solid fa-arrow-left"

    @expose("/home", methods=["GET"])
    async def home(self, request: Request) -> RedirectResponse:
        return RedirectResponse(url="/")


def setup_admin(app: FastAPI, engine: Engine, settings: Settings) -> Admin:
    admin = Admin(
        app,
        engine,
        authentication_backend=AdminAuth(settings) if settings.admin_auth_enabled else None,
    )
    for view in (ProductAdmin, SessionAdmin, ScanAdmin):
        admin.add_view(view)
    admin.add_base_view(HomeLink)
    return admin
