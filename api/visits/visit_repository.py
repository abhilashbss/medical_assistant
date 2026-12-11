from sqlalchemy import select, desc, func
from sqlalchemy.ext.asyncio import AsyncSession
from .models import Visit

class VisitRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_summary(self, user_id: str):
        # Total count
        total_query = select(func.count()).select_from(Visit).where(Visit.user_id == user_id)
        total_result = await self.session.execute(total_query)
        total_count = total_result.scalar() or 0

        # Counts by specialty
        specialty_query = select(Visit.specialty, func.count()).where(Visit.user_id == user_id).group_by(Visit.specialty)
        specialty_result = await self.session.execute(specialty_query)
        counts_by_specialty = {row[0]: row[1] for row in specialty_result.all() if row[0]}

        return {
            "total_count": total_count,
            "counts_by_specialty": counts_by_specialty
        }

    async def get_filtered(self, user_id: str, start_date=None, end_date=None, doctor_name=None, specialty=None):
        query = select(Visit).where(Visit.user_id == user_id)
        
        if start_date:
            query = query.where(Visit.visit_date >= start_date)
        if end_date:
            query = query.where(Visit.visit_date <= end_date)
        if doctor_name:
            query = query.where(Visit.doctor_name.ilike(f"%{doctor_name}%"))
        if specialty:
            query = query.where(Visit.specialty.ilike(specialty))
            
        query = query.order_by(desc(Visit.visit_date), desc(Visit.created_at))
        
        result = await self.session.execute(query)
        return result.scalars().all()
