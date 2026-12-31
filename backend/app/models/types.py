from sqlalchemy import Enum, JSON, Numeric
from sqlalchemy.dialects.postgresql import JSONB

Json = JSON().with_variant(JSONB(), "postgresql")
Money = Numeric(12, 2)


def enum_type(enum):
    return Enum(enum, name=enum.__name__.lower(), native_enum=False, create_constraint=True,
                validate_strings=True)
