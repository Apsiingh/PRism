from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from backend.database.models import IdempotencyKeyRecord


async def claim_delivery_id(session: AsyncSession, delivery_id: str, event_type: str) -> bool:
    """Atomically claim a GitHub X-GitHub-Delivery UUID. Returns True if new, False if duplicate."""
    stmt = (
        insert(IdempotencyKeyRecord)
        .values(delivery_id=delivery_id, event_type=event_type)
        .on_conflict_do_nothing(index_elements=["delivery_id"])
    )
    result = await session.execute(stmt)
    return (result.rowcount or 0) > 0
