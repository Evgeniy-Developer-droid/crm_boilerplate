"""Bootstrap script: creates the first Organization + Owner user.

Needed because every write endpoint for organizations/users requires an
authenticated Owner — on a fresh database there is no one to log in as yet.

Usage:
    python -m app.scripts.seed_owner <org_name> <vertical_type> <country> \
        <owner_email> <owner_password> <owner_name>
"""

import asyncio
import sys

from app.core.db import async_session_factory
from app.core.security import hash_password
from app.modules.organizations.models import Organization, VerticalType
from app.modules.users.models import User, UserRole


async def seed_owner(
    org_name: str,
    vertical_type: str,
    country: str,
    owner_email: str,
    owner_password: str,
    owner_name: str,
) -> None:
    async with async_session_factory() as session:
        organization = Organization(name=org_name, vertical_type=VerticalType(vertical_type), country=country)
        session.add(organization)
        await session.flush()

        owner = User(
            email=owner_email,
            password_hash=hash_password(owner_password),
            role=UserRole.OWNER,
            display_name=owner_name,
        )
        session.add(owner)
        await session.commit()
        print(f"Created organization {organization.id} and owner user {owner.id} ({owner.email})")


def main() -> None:
    if len(sys.argv) != 7:
        print(__doc__)
        raise SystemExit(1)
    org_name, vertical_type, country, owner_email, owner_password, owner_name = sys.argv[1:7]
    asyncio.run(seed_owner(org_name, vertical_type, country, owner_email, owner_password, owner_name))


if __name__ == "__main__":
    main()
