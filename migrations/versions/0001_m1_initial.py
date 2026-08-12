"""M1 初始 schema。

Revision ID: 0001_m1_initial
Revises:
Create Date: 2026-08-11
"""

from alembic import op

from app.storage import metadata


revision = "0001_m1_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    metadata.create_all(bind=op.get_bind())


def downgrade():
    metadata.drop_all(bind=op.get_bind())
