"""0003 Procrastinate job schema, applied through Alembic (one history; SP-1).

The SQL is the schema shipped with the installed Procrastinate release. It is
applied once here; a Procrastinate upgrade that changes its schema needs its
own migration that runs that release's migration SQL.

Revision ID: 0003
Revises: 0002
Create Date: 2026-11-08
"""

from alembic import op

from deeptutor.institution.db.privileges import apply_grants

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    from procrastinate.schema import SchemaManager

    sql = SchemaManager.get_schema()
    # The script contains literal '%' characters: send it through the raw psycopg
    # connection with no parameters, so nothing is parsed as a placeholder. It
    # runs inside Alembic's open transaction.
    op.get_bind().connection.driver_connection.execute(sql)
    apply_grants(op.get_bind())


def downgrade() -> None:
    op.get_bind().connection.driver_connection.execute(
        """
        DO $$
        DECLARE r record;
        BEGIN
          FOR r IN SELECT tablename FROM pg_tables
                   WHERE schemaname = 'public' AND tablename LIKE 'procrastinate%' LOOP
            EXECUTE format('DROP TABLE IF EXISTS %I CASCADE', r.tablename);
          END LOOP;
          FOR r IN SELECT p.oid::regprocedure AS sig FROM pg_proc p
                   JOIN pg_namespace n ON n.oid = p.pronamespace
                   WHERE n.nspname = 'public' AND p.proname LIKE 'procrastinate%' LOOP
            EXECUTE format('DROP FUNCTION IF EXISTS %s CASCADE', r.sig);
          END LOOP;
          FOR r IN SELECT t.typname FROM pg_type t
                   JOIN pg_namespace n ON n.oid = t.typnamespace
                   WHERE n.nspname = 'public' AND t.typname LIKE 'procrastinate%'
                     AND t.typtype IN ('e', 'c') LOOP
            EXECUTE format('DROP TYPE IF EXISTS %I CASCADE', r.typname);
          END LOOP;
        END $$;
        """
    )
