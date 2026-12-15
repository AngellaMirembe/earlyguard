"""Initial EarlyGuard schema with optional PostGIS spatial indexes.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-10
"""
from alembic import op
from sqlalchemy import text
from app.core.database import Base
import app.models  # noqa: F401

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    is_pg = bind.dialect.name == "postgresql"
    if is_pg:
        op.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))
    Base.metadata.create_all(bind=bind)
    if is_pg:
        # Add PostGIS functional GIST indexes for fast radius queries
        for tbl, lat_col, lng_col in [
            ("sensor_stations", "lat", "lng"),
            ("healthcare_facilities", "lat", "lng"),
            ("evacuation_centres", "lat", "lng"),
            ("emergency_incidents", "lat", "lng"),
            ("incident_reports", "lat", "lng"),
        ]:
            op.execute(
                text(
                    f"CREATE INDEX IF NOT EXISTS ix_{tbl}_postgis_geog "
                    f"ON {tbl} USING GIST ((ST_SetSRID(ST_MakePoint({lng_col}, {lat_col}), 4326)::geography))"
                )
            )


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
