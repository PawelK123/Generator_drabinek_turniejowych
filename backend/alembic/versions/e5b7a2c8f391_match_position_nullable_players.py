"""matches: position, player1_id moze byc pusty (drabinka z nieobsadzonymi miejscami)

Revision ID: e5b7a2c8f391
Revises: d4a6c93e18b5
Create Date: 2026-11-29 14:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'e5b7a2c8f391'
down_revision: Union[str, Sequence[str], None] = 'd4a6c93e18b5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'matches',
        sa.Column('position', sa.Integer(), server_default=sa.text('0'), nullable=False),
    )
    op.alter_column('matches', 'player1_id', existing_type=sa.Integer(), nullable=True)


def downgrade() -> None:
    # mecze z pustym player1_id nie mają sensu bez nowej struktury, więc je usuwamy
    op.execute("DELETE FROM matches WHERE player1_id IS NULL")
    op.alter_column('matches', 'player1_id', existing_type=sa.Integer(), nullable=False)
    op.drop_column('matches', 'position')
