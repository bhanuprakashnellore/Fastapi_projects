import asyncio
from database import async_session, Task, PriorityEnum
from datetime import datetime

async def seed_database():
    """Insert sample data into the tasks table"""
    
    sample_tasks = [
        {
            "title": "Complete project documentation",
            "description": "Write comprehensive documentation for the CRUD API project",
            "priority": PriorityEnum.high,
            "completed": False
        },
        {
            "title": "Fix database connection",
            "description": "Resolve MySQL connection issues",
            "priority": PriorityEnum.high,
            "completed": True
        },
        {
            "title": "Add user authentication",
            "description": "Implement JWT-based authentication",
            "priority": PriorityEnum.medium,
            "completed": False
        },
        {
            "title": "Write unit tests",
            "description": "Create unit tests for all API endpoints",
            "priority": PriorityEnum.medium,
            "completed": False
        },
        {
            "title": "Review code",
            "description": "Code review for new features",
            "priority": PriorityEnum.low,
            "completed": False
        },
        {
            "title": "Update dependencies",
            "description": "Update all project dependencies to latest versions",
            "priority": PriorityEnum.low,
            "completed": False
        }
    ]
    
    async with async_session() as session:
        try:
            for task_data in sample_tasks:
                task = Task(**task_data)
                session.add(task)
            
            await session.commit()
            print(f"✅ Successfully inserted {len(sample_tasks)} sample tasks!")
            
        except Exception as e:
            await session.rollback()
            print(f"❌ Error inserting data: {e}")

if __name__ == "__main__":
    asyncio.run(seed_database())
