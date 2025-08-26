"""
Модуль с CRUD-операциями для модели Receipt.
"""
from typing import Optional
from datetime import date

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from app.models.receipt import Receipt, Item, ReceiptsInvoice
from app.schemas.receipt import ReceiptCreate


async def get_receipt(db: AsyncSession, receipt_id: int):
    """Получить чек по ID."""
    result = await db.execute(
        select(Receipt).options(selectinload(Receipt.items), selectinload(Receipt.user),
                                selectinload(Receipt.organization),
                                selectinload(Receipt.invoices)).where(Receipt.receipt_id == receipt_id)
    )
    return result.scalars().first()


async def get_receipts(
        db: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        user_id: Optional[int] = None,
        org_id: Optional[int] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        sort_by: Optional[str] = None,
        sort_order: Optional[str] = None
):
    """Получить список чеков с фильтрацией и сортировкой."""
    query = select(Receipt).options(
        selectinload(Receipt.items),
        selectinload(Receipt.user),
        selectinload(Receipt.organization),
        selectinload(Receipt.invoices)
    )

    if user_id:
        query = query.filter(Receipt.user_id == user_id)
    if org_id:
        query = query.filter(Receipt.org_id == org_id)
    if start_date:
        query = query.filter(Receipt.created_at >= start_date)
    if end_date:
        query = query.filter(Receipt.created_at <= end_date)

    if sort_by:
        if sort_order == "desc":
            query = query.order_by(getattr(Receipt, sort_by).desc())
        else:
            query = query.order_by(getattr(Receipt, sort_by).asc())

    query = query.offset(skip).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


async def create_receipt(db: AsyncSession, receipt: ReceiptCreate):
    """Создать новый чек."""
    db_receipt = Receipt(receipt_sum=receipt.receipt_sum, user_id=receipt.user_id, org_id=receipt.org_id)
    db.add(db_receipt)
    await db.flush()

    for item_data in receipt.items:
        db_item = Item(**item_data.model_dump(), receipt_id=db_receipt.receipt_id)
        db.add(db_item)

    await db.commit()
    result = await db.execute(
        select(Receipt)
        .options(
            selectinload(Receipt.items),
            selectinload(Receipt.user),
            selectinload(Receipt.organization)
        )
        .where(Receipt.receipt_id == db_receipt.receipt_id)
    )
    return db_receipt


async def link_receipt_to_invoice(db: AsyncSession, receipt_id: int, invoice_id: int):
    """Связать чек с накладной."""
    db_receipt_invoice = ReceiptsInvoice(receipt_id=receipt_id, invoice_id=invoice_id)
    db.add(db_receipt_invoice)
    await db.commit()
    return db_receipt_invoice


# Аналитика
async def get_sales_by_organization(db: AsyncSession):
    """Получить аналитику по продажам в разрезе организаций."""
    query = text("""
                 SELECT o.org_name,
                        o.legal_form,
                        COUNT(DISTINCT c.receipt_id) as total_receipts,
                        SUM(c.receipt_sum)           as total_revenue,
                        AVG(c.receipt_sum)           as avg_check_amount
                 FROM organizations o
                          JOIN receipts c ON o.org_id = c.org_id
                 GROUP BY o.org_id, o.org_name, o.legal_form
                 ORDER BY total_revenue DESC;
                 """)
    result = await db.execute(query)
    return result.all()


async def get_receipts_by_user_for_period(db: AsyncSession, user_id: int, start_date: date, end_date: date):
    """Получить чеки пользователя за определенный период."""
    query = text("""
                 SELECT c.receipt_id,
                        c.created_at,
                        c.receipt_sum,
                        o.org_name,
                        o.legal_form,
                        STRING_AGG(i.item_name, ', ') as items
                 FROM receipts c
                          JOIN organizations o ON c.org_id = o.org_id
                          JOIN items i ON c.receipt_id = i.receipt_id
                 WHERE c.user_id = :user_id
                   AND c.created_at BETWEEN :start_date AND :end_date
                 GROUP BY c.receipt_id, o.org_name, o.legal_form
                 ORDER BY c.created_at DESC;
                 """)
    result = await db.execute(query, {"user_id": user_id, "start_date": start_date, "end_date": end_date})
    return result.all()


async def get_items_by_category(db: AsyncSession):
    """Получить аналитику по товарам в разрезе категорий."""
    query = text("""
                 SELECT CASE
                            WHEN i.item_type BETWEEN 1 AND 5 THEN 'Food'
                            WHEN i.item_type BETWEEN 12 AND 17 THEN 'Services'
                            WHEN i.item_type = 26 THEN 'Alcohol'
                            ELSE 'Other'
                            END              as category,
                        COUNT(*)             as items_sold,
                        SUM(i.item_quantity) as total_quantity,
                        SUM(i.item_sum)      as total_revenue
                 FROM items i
                 GROUP BY category
                 ORDER BY total_revenue DESC;
                 """)
    result = await db.execute(query)
    return result.all()
