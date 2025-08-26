"""
Эндпоинты для работы с чеками.
"""
from typing import List, Optional
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.dependencies import get_current_user
from app.crud import crud_receipt
from app.db.session import get_db
from app.schemas import receipt as receipt_schema
from app.schemas.receipt import User

router = APIRouter()


@router.get(
    "/receipts/",
    response_model=List[receipt_schema.Receipt],
    summary="Получение списка чеков с фильтрацией и сортировкой",
    responses={401: {"description": "Не авторизован"}}
)
async def read_receipts(
        skip: int = 0,
        limit: int = 100,
        user_id: Optional[int] = None,
        org_id: Optional[int] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        sort_by: Optional[str] = None,
        sort_order: Optional[str] = None,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """Получить список чеков."""
    receipts = await crud_receipt.get_receipts(
        db, skip=skip, limit=limit, user_id=user_id, org_id=org_id,
        start_date=start_date, end_date=end_date, sort_by=sort_by, sort_order=sort_order
    )
    return receipts


@router.get(
    "/receipts/{receipt_id}",
    response_model=receipt_schema.Receipt,
    summary="Получение чека по ID",
    responses={401: {"description": "Не авторизован"}, 404: {"description": "Чек не найден"}}
)
async def read_receipt(
        receipt_id: int,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """Получить чек по ID."""
    db_receipt = await crud_receipt.get_receipt(db, receipt_id=receipt_id)
    if db_receipt is None:
        raise HTTPException(status_code=404, detail="Чек не найден")
    return db_receipt


@router.post(
    "/receipts/",
    response_model=receipt_schema.Receipt,
    status_code=status.HTTP_201_CREATED,
    summary="Создание нового чека",
    responses={401: {"description": "Не авторизован"}}
)
async def create_receipt(
        receipt: receipt_schema.ReceiptCreate,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """Создать новый чек."""
    return await crud_receipt.create_receipt(db=db, receipt=receipt)


@router.get(
    "/receipts/{receipt_id}/full",
    response_model=receipt_schema.Receipt,
    summary="Получение полной информации о чеке",
    responses={401: {"description": "Не авторизован"}, 404: {"description": "Чек не найден"}}
)
async def read_full_receipt(
        receipt_id: int,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """
    Получить полную информацию о чеке.
    """
    db_receipt = await crud_receipt.get_receipt(db, receipt_id=receipt_id)
    if db_receipt is None:
        raise HTTPException(status_code=404, detail="Чек не найден")
    return db_receipt


@router.post(
    "/receipts/{receipt_id}/invoices/{invoice_id}",
    status_code=status.HTTP_201_CREATED,
    summary="Связывание чека с накладной",
    responses={401: {"description": "Не авторизован"}}
)
async def link_receipt_to_invoice(
        receipt_id: int,
        invoice_id: int,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """
    Связать чек с накладной.
    """
    return await crud_receipt.link_receipt_to_invoice(db, receipt_id=receipt_id, invoice_id=invoice_id)


# Эндпоинты для Аналитики
@router.get(
    "/analysis/sales_by_organization",
    response_model=List[receipt_schema.SalesByOrganization],
    summary="Анализ продаж по организациям",
    responses={401: {"description": "Не авторизован"}}
)
async def analysis_sales_by_organization(
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """
    Анализ продаж по организациям.
    """
    sales_data = await crud_receipt.get_sales_by_organization(db)
    return sales_data


@router.get(
    "/users/{user_id}/receipts_by_date",
    response_model=List[receipt_schema.UserReceipt],
    summary="Поиск чеков по пользователю за период",
    responses={401: {"description": "Не авторизован"}}
)
async def analysis_receipts_by_user_for_period(
        user_id: int,
        start_date: date,
        end_date: date,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """
    Поиск чеков по пользователю за период.
    """
    user_receipts = await crud_receipt.get_receipts_by_user_for_period(db, user_id=user_id, start_date=start_date,
                                                                   end_date=end_date)
    return user_receipts


@router.get(
    "/analysis/items_by_category",
    response_model=List[receipt_schema.ItemsByCategory],
    summary="Анализ товаров/услуг по категориям",
    responses={401: {"description": "Не авторизован"}}
)
async def analysis_items_by_category(
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """
    Анализ товаров/услуг по категориям.
    """
    items_data = await crud_receipt.get_items_by_category(db)
    return items_data
