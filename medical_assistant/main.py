from fastapi import FastAPI, Path, HTTPException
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
    result = create_visit(data)
    if result[0] == 422:
        raise HTTPException(status_code=422, detail=result[1])
    return result[1]

@app.get("/visits/{visitId}")
async def retrieve_visit(visitId: str):
    status, visit = get_visit(visitId)
    if status == 404:
        raise HTTPException(status_code=404, detail="Visit not found")
    return visit

@app.get("/visits/")
async def get_all_visits(doctor_name: str = None, specialty: str = None, from_date: str = None, to_date: str = None):
    visits = list_visits(doctor_name=doctor_name, specialty=specialty, from_date=from_date, to_date=to_date)
    return {"visits": visits}

@app.put("/visits/{visitId}")
async def modify_visit(visitId: str, data: dict):
    result = update_visit(visitId, data)
    if result == 404:
        raise HTTPException(status_code=404, detail="Visit not found")
    return {"status": "updated"}

@app.delete("/visits/{visitId}", status_code=204)
async def remove_visit(visitId: str):
    result = delete_visit(visitId)
    if result == 404:
        raise HTTPException(status_code=404, detail="Visit not found")
    return None

@app.post("/visits/{visitId}/medications", status_code=201)
async def record_medication(visitId: str, data: dict):
    result = post_medication(visitId, data)
    if result == 400:
        raise HTTPException(status_code=400, detail="Missing required fields")
    if result == 404:
        raise HTTPException(status_code=404, detail="Visit not found")
    
    status, med_id, med_create = result
    return {"id": med_id, **med_create.model_dump()}



if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
