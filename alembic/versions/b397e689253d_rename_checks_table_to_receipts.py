"""Rename receipts
     table to receipts

Revision ID: b397e689253d
Revises: 4c35167a7a1a
Create Date: 2025-08-26 18:07:20.778148

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'b397e689253d'
down_revision: Union[str, Sequence[str], None] = '4c35167a7a1a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Переименовываем таблицу 'receipts' в 'receipts'
    op.rename_table('checks', 'receipts')
    op.rename_table('check_invoices', 'receipt_invoices')
    # Обновляем ссылки в ассоциативной таблице
    op.alter_column('receipt_invoices', 'check_id', new_column_name='receipt_id')
    # Обновляем ссылки в таблице товаров
    op.alter_column('items', 'check_id', new_column_name='receipt_id')


def downgrade() -> None:
    """Downgrade schema."""
    # Откатываем изменения в обратном порядке
    op.alter_column('items', 'receipt_id', new_column_name='check_id')
    op.alter_column('receipt_invoices', 'receipt_id', new_column_name='check_id')
    op.rename_table('receipt_invoices', 'check_invoices')
    op.rename_table('receipts', 'checks')
