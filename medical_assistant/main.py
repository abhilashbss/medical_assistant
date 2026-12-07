from fastapi import FastAPI, Path, HTTPException, Response
from medical_assistant.routes.medications import post_medication
from medical_assistant.routes.visits import create_visit, get_visit, list_visits, update_visit, delete_visit
from medical_assistant.db.session import init_db
from medical_assistant.models.medication import MedicationCreate
import uvicorn

app = FastAPI()

@app.on_event("startup")
async def startup_event():
    init_db()

@app.post("/visits/", status_code=201)
async def record_visit(data: dict):
    # In a real application, we would extract user_id from the JWT token or session.
    # Since authentication is not yet implemented in the app, we simulate it here.
    user_id = "test_user" 
    result = create_visit(data, user_id=user_id)
    if isinstance(result, tuple):
        status, visit = result
        if status == 422:
            raise HTTPException(status_code=422, detail=visit.get("error", "Validation error") if isinstance(visit, dict) else visit)
        if status == 401:
            raise HTTPException(status_code=401, detail="Unauthorized")
        return visit
    
    # Handle cases where create_visit might return just a status code (from HEAD)
    if result == 422:
        raise HTTPException(status_code=422, detail="Validation error")
    if result == 401:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return result

@app.get("/visits/{visitId}")
async def retrieve_visit(visitId: str):
    result = get_visit(visitId)
    if isinstance(result, tuple):
        status, visit = result
        if status == 404:
            raise HTTPException(status_code=404, detail="Visit not found")
        return visit
    
    if not result:
        raise HTTPException(status_code=404, detail="Visit not found")
    return result

@app.get("/visits/")
async def get_all_visits(doctor_name: str = None, specialty: str = None, from_date: str = None, to_date: str = None):
    visits = list_visits(doctor_name=doctor_name, specialty=specialty, from_date=from_date, to_date=to_date)
    return {"visits": visits}

@app.put("/visits/{visitId}")
async def modify_visit(visitId: str, data: dict):
    result = update_visit(visitId, data)
    if result == 404:
        raise HTTPException(status_code=404, detail="Visit not found")
    
    if isinstance(result, tuple):
        return result[1]
    
    if result == 200:
        return {"status": "updated"}
    
    return result

@app.delete("/visits/{visitId}", status_code=204)
async def remove_visit(visitId: str):
    result = delete_visit(visitId)
    if result == 404:
        raise HTTPException(status_code=404, detail="Visit not found")
    return Response(status_code=204)

@app.post("/visits/{visitId}/medications", status_code=201)
async def record_medication(visitId: str, data: dict):
    result = post_medication(visitId, data)
    if result == 400:
        raise HTTPException(status_code=400, detail="Missing required fields")
    if result == 404:
        raise HTTPException(status_code=404, detail="Visit not found")
    
    # The incoming side (previous build unit) returns (status, med_id, med_create)
    # We adapt to that interface.
    if isinstance(result, tuple) and len(result) == 3:
        status, med_id, med_create = result
        return {"id": med_id, **med_create.model_dump()}
    
    # Fallback for the other side (status, med_id)
    if isinstance(result, tuple) and len(result) == 2:
        status, med_id = result
        return {"id": med_id, **data}
        
    return result

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
