from datetime import datetime, timezone
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from backend.database.models import FindingRecord, HITLFeedbackRecord, HITLReviewRecord, PRReviewRecord
from backend.models.findings import Finding


class ReviewRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create_review(self, review_id: str, repo: str, pr_number: int, head_sha: str, status: str = "pending") -> PRReviewRecord:
        record = PRReviewRecord(review_id=review_id, repo=repo, pr_number=pr_number, head_sha=head_sha, status=status)
        self.session.add(record)
        await self.session.flush()
        return record

    async def get_review(self, review_id: str) -> PRReviewRecord | None:
        stmt = select(PRReviewRecord).where(PRReviewRecord.review_id == review_id)
        res = await self.session.execute(stmt)
        return res.scalar_one_or_none()

    async def list_reviews(self, limit: int = 50, offset: int = 0) -> list[PRReviewRecord]:
        stmt = select(PRReviewRecord).order_by(PRReviewRecord.created_at.desc()).limit(limit).offset(offset)
        res = await self.session.execute(stmt)
        return list(res.scalars().all())

    async def update_review_status(
        self,
        review_id: str,
        status: str,
        overall_confidence: float | None = None,
        total_cost_usd: float | None = None,
        summary: str | None = None,
    ) -> None:
        values: dict = {"status": status, "updated_at": datetime.now(timezone.utc)}
        if overall_confidence is not None:
            values["overall_confidence"] = overall_confidence
        if total_cost_usd is not None:
            values["total_cost_usd"] = total_cost_usd
        if summary is not None:
            values["summary"] = summary
        await self.session.execute(update(PRReviewRecord).where(PRReviewRecord.review_id == review_id).values(**values))

    async def save_findings(self, review_id: str, findings: list[Finding]) -> None:
        for f in findings:
            self.session.add(
                FindingRecord(
                    review_id=review_id,
                    agent_type=f.agent_type.value,
                    severity=f.severity.value,
                    category=f.category,
                    summary=f.summary,
                    file_path=f.file_path,
                    line_start=f.line_start,
                    line_end=f.line_end,
                    suggestion=f.suggestion,
                    confidence=f.confidence,
                    rationale=f.rationale,
                    agent_agreement=f.agent_agreement,
                )
            )
        await self.session.flush()

    async def get_findings(self, review_id: str) -> list[FindingRecord]:
        stmt = select(FindingRecord).where(FindingRecord.review_id == review_id).order_by(FindingRecord.confidence.desc())
        res = await self.session.execute(stmt)
        return list(res.scalars().all())

    async def enqueue_hitl(self, review_id: str, reason: str) -> HITLReviewRecord:
        record = HITLReviewRecord(review_id=review_id, reason=reason, status="pending")
        self.session.add(record)
        await self.session.flush()
        return record

    async def list_hitl_queue(self, status: str = "pending") -> list[HITLReviewRecord]:
        stmt = select(HITLReviewRecord).where(HITLReviewRecord.status == status).order_by(HITLReviewRecord.created_at.desc())
        res = await self.session.execute(stmt)
        return list(res.scalars().all())

    async def resolve_hitl(self, review_id: str, status: str, reviewer: str, decision_notes: str = "") -> None:
        await self.session.execute(
            update(HITLReviewRecord)
            .where(HITLReviewRecord.review_id == review_id)
            .values(status=status, reviewer=reviewer, decision_notes=decision_notes, resolved_at=datetime.now(timezone.utc))
        )
        self.session.add(HITLFeedbackRecord(review_id=review_id, action=status, comment=decision_notes, reviewer=reviewer))
        await self.session.flush()
