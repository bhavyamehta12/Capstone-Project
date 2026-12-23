from alembic import op

revision = "006"
down_revision = "005"


def set_types(values):
    op.drop_constraint("asset_req_type_check", "asset_requests", type_="check")
    op.create_check_constraint("asset_req_type_check", "asset_requests", "request_type IN (" + values + ")")


def upgrade():
    set_types("'RETURN','REPLACEMENT','NEW'")


def downgrade():
    set_types("'RETURN','REPLACEMENT'")
