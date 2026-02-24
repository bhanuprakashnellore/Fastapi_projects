from fastapi import FastAPI, HTTPException, BackgroundTasks, Depends
from fastapi.middleware.cors import CORSMiddleware
import uuid
from datetime import datetime
import json
import redis.asyncio as aioredis
from functools import wraps
import asyncio

# Initialize FastAPI app
app = FastAPI(
    title="Background Tasks & Caching System",
    description="FastAPI app with background tasks and Redis caching",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Redis client
redis_client = None

# In-memory task store
task_store: dict = {}

# Task Status enum
class TaskStatus:
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"

# Startup & Shutdown events
@app.on_event("startup")
async def startup():
    global redis_client
    try:
        redis_client = await aioredis.from_url("redis://localhost:6379", decode_responses=True)
        print("✅ Connected to Redis")
    except Exception as e:
        print(f"⚠️  Redis connection failed (optional): {e}")
        redis_client = None

@app.on_event("shutdown")
async def shutdown():
    if redis_client:
        await redis_client.close()
        print("Redis connection closed")

# Cache decorator
def cache_response(ttl: int = 300, prefix: str = "cache"):
    """Decorator that caches endpoint responses in Redis."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            if not redis_client:
                return await func(*args, **kwargs)
            
            key = f"{prefix}:{func.__name__}:{hash(str(args) + str(kwargs))}"
            
            try:
                cached = await redis_client.get(key)
                if cached:
                    print(f"Cache hit for {key}")
                    return json.loads(cached)
            except Exception as e:
                print(f"Cache read error: {e}")
            
            result = await func(*args, **kwargs)
            try:
                await redis_client.setex(key, ttl, json.dumps(result, default=str))
            except Exception as e:
                print(f"Cache write error: {e}")
            
            return result
        return wrapper
    return decorator

# Background task functions
async def generate_report(task_id: str, params: dict):
    """Simulate a long-running report generation."""
    task_store[task_id]["status"] = TaskStatus.RUNNING
    task_store[task_id]["started_at"] = datetime.utcnow().isoformat()
    
    try:
        await asyncio.sleep(10)  # Replace with actual processing
        
        task_store[task_id]["status"] = TaskStatus.COMPLETED
        task_store[task_id]["result"] = {
            "report_url": f"/reports/{task_id}.pdf",
            "rows_processed": 15000
        }
    except Exception as e:
        task_store[task_id]["status"] = TaskStatus.FAILED
        task_store[task_id]["error"] = str(e)
    
    task_store[task_id]["finished_at"] = datetime.utcnow().isoformat()

async def send_email(task_id: str, email: str):
    """Simulate sending an email."""
    task_store[task_id]["status"] = TaskStatus.RUNNING
    task_store[task_id]["started_at"] = datetime.utcnow().isoformat()
    
    try:
        await asyncio.sleep(5)  # Replace with actual email sending
        
        task_store[task_id]["status"] = TaskStatus.COMPLETED
        task_store[task_id]["result"] = {
            "email_sent_to": email,
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        task_store[task_id]["status"] = TaskStatus.FAILED
        task_store[task_id]["error"] = str(e)
    
    task_store[task_id]["finished_at"] = datetime.utcnow().isoformat()

# Routes
@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Background Tasks & Caching API",
        "docs": "/docs",
        "endpoints": {
            "create_report": "POST /tasks/report",
            "send_email": "POST /tasks/email",
            "get_task_status": "GET /tasks/{task_id}",
            "expensive_query": "GET /expensive-query",
            "admin_dashboard": "GET /admin/dashboard"
        }
    }

@app.post("/tasks/report")
async def create_report(background_tasks: BackgroundTasks):
    """Create a background task for report generation"""
    task_id = str(uuid.uuid4())
    task_store[task_id] = {
        "id": task_id,
        "type": "report",
        "status": TaskStatus.PENDING,
        "created_at": datetime.utcnow().isoformat()
    }
    background_tasks.add_task(generate_report, task_id, {})
    return {"task_id": task_id, "status": "pending"}

@app.post("/tasks/email")
async def create_email_task(email: str, background_tasks: BackgroundTasks):
    """Create a background task for sending email"""
    task_id = str(uuid.uuid4())
    task_store[task_id] = {
        "id": task_id,
        "type": "email",
        "status": TaskStatus.PENDING,
        "email": email,
        "created_at": datetime.utcnow().isoformat()
    }
    background_tasks.add_task(send_email, task_id, email)
    return {"task_id": task_id, "status": "pending"}

@app.get("/tasks/{task_id}")
async def get_task_status(task_id: str):
    """Get the status of a background task"""
    if task_id not in task_store:
        raise HTTPException(status_code=404, detail="Task not found")
    return task_store[task_id]

@app.get("/expensive-query")
@cache_response(ttl=600, prefix="query_cache")
async def expensive_query():
    """Expensive query with caching"""
    await asyncio.sleep(3)  # Simulate expensive operation
    return {
        "total_orders": 15000,
        "total_revenue": 250000.00,
        "generated_at": datetime.utcnow().isoformat(),
        "cached": False
    }

@app.get("/admin/dashboard")
async def admin_dashboard():
    """Admin dashboard with task and cache statistics"""
    tasks = list(task_store.values())
    task_stats = {
        "total": len(tasks),
        "pending": sum(1 for t in tasks if t["status"] == TaskStatus.PENDING),
        "running": sum(1 for t in tasks if t["status"] == TaskStatus.RUNNING),
        "completed": sum(1 for t in tasks if t["status"] == TaskStatus.COMPLETED),
        "failed": sum(1 for t in tasks if t["status"] == TaskStatus.FAILED),
    }
    
    cache_stats = {
        "status": "connected" if redis_client else "disconnected",
        "hits": 0,
        "misses": 0,
        "total_keys": 0
    }
    
    if redis_client:
        try:
            info = await redis_client.info("stats")
            cache_stats.update({
                "hits": info.get("keyspace_hits", 0),
                "misses": info.get("keyspace_misses", 0),
                "hit_rate": round(
                    info.get("keyspace_hits", 0) /
                    max(info.get("keyspace_hits", 0) + info.get("keyspace_misses", 0), 1) * 100,
                    2
                ),
                "total_keys": await redis_client.dbsize()
            })
        except Exception as e:
            print(f"Error getting cache stats: {e}")
    
    return {
        "tasks": task_stats,
        "cache": cache_stats,
        "recent_tasks": sorted(tasks, key=lambda t: t.get("created_at", ""), reverse=True)[:10]
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "redis": "connected" if redis_client else "disconnected",
        "tasks_in_store": len(task_store)
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8003, reload=True)
