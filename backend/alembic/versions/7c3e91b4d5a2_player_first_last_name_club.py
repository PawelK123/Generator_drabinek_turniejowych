"""player: first_name, last_name, club

Revision ID: 7c3e91b4d5a2
Revises: 2a6ea0f4a293
Create Date: 2026-11-17 13:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '7c3e91b4d5a2'
down_revision: Union[str, Sequence[str], None] = '2a6ea0f4a293'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Zamienia players.name na first_name + last_name i dodaje opcjonalny club."""
    op.add_column('players', sa.Column('first_name', sa.String(length=100), nullable=True))
    op.add_column('players', sa.Column('last_name', sa.String(length=100), nullable=True))
    op.add_column('players', sa.Column('club', sa.String(length=100), nullable=True))

    # Przenosimy istniejących zawodników: pierwsze słowo = imię, reszta = nazwisko.
    # Nazwa jednowyrazowa dostaje nazwisko "-", żeby kolumna mogła być NOT NULL.
    op.execute(
        """
        UPDATE players SET
            first_name = split_part(btrim(name), ' ', 1),
            last_name = COALESCE(
                NULLIF(btrim(substr(btrim(name), length(split_part(btrim(name), ' ', 1)) + 1)), ''),
                '-'
            )
        """
    )

    op.alter_column('players', 'first_name', nullable=False)
    op.alter_column('players', 'last_name', nullable=False)
    op.drop_column('players', 'name')


def downgrade() -> None:
    """Przywraca jedno pole name (imię + nazwisko); klub jest tracony."""
    op.add_column('players', sa.Column('name', sa.String(length=100), nullable=True))
    op.execute("UPDATE players SET name = btrim(first_name || ' ' || last_name)")
    op.alter_column('players', 'name', nullable=False)
    op.drop_column('players', 'club')
    op.drop_column('players', 'last_name')
    op.drop_column('players', 'first_name')
