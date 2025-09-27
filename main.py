from fastapi import FastAPI, Path, HTTPException, Query
from pydantic import BaseModel,Field,computed_field
import json
from typing import Annotated,Literal,Optional
from fastapi.responses import JSONResponse

app = FastAPI()

#Literal is used to restrict the value of a variable to a specific set of string values.
class Patient(BaseModel):
    id: Annotated[str, Field(...,description="ID of the patient", examples=["P001"])]
    name: Annotated[str, Field(...,description="Name of the patient")]
    city: Annotated[str, Field(...,description="Current city of the patient")]
    age: Annotated[int, Field(...,description="Age of the patient", gt=0, le=120, examples=[25,30])]
    gender: Annotated[Literal['male','female','others'],Field(...,description='Gender of the patient')]
    height: Annotated[float, Field(...,description="Height of the patient in mtrs", gt=0)] 
    weight: Annotated[float, Field(...,description="Weight of the patient in kgs", gt=0)]

    @computed_field
    @property
    def bmi(self) -> float:
        return round(self.weight / (self.height**2), 2)
    
    @computed_field
    @property
    def verdict(self) -> str:
        if self.bmi < 18.5:
            return "Underweight"
        elif 18.5 <= self.bmi < 24.9:
            return "Normal weight"
        elif 25 <= self.bmi < 29.9:
            return "Overweight"
        else:
            return "Obesity"

class PatientUpdate(BaseModel):
    name: Annotated[Optional[str], Field(default=None)]
    city: Annotated[Optional[str], Field(default=None)]
    age: Annotated[Optional[str], Field(default=None)]
    gender: Annotated[Optional[Literal['male','female','other']], Field(default=None)]
    height: Annotated[Optional[float], Field(default=None,gt=0)] 
    weight: Annotated[Optional[float], Field(default=None,gt=0)] 

def load_data():
    with open("patients.json",'r') as f:
        data = json.load(f)
    return data

def save_data(data):
    with open("patients.json",'w') as f:
        #indent=1 is used to pretty print the json data with an indentation of 1 space.
        json.dump(data,f,indent=1)

@app.get("/")
def hello():
    return {"message": "Hello, World!"}

@app.get("/about") 
def about():
    return {"message": "This is a simple FastAPI application."}

@app.get("/patients")
def get_patients():
    data = load_data()
    return data

#Path() in fastAPI is used to define and validate path parameters in your API endpoints.
#Path(...) indicates that the parameter is required.
#Here "description" and "example" are metadata for documentation purposes.available in the interactive API docs(localhost:8000/docs)
@app.get("/patients/{patient_id}")
def get_patient(patient_id: str = Path(..., description="The ID of the patient to retrieve",example="P001")):
    #load all the patients
    data = load_data()
    patient = data.get(patient_id)
    if patient:
        return patient
    #HttpException is a special built in exception in FastAPI used to return HTTP error responses from your API endpoints.
    # return {"error": "Patient not found"}
    raise HTTPException(status_code=404, detail="Patient not found")

#Query() in FastAPI is used to define and validate query parameters in your API endpoints.
#Query(...) indicates that the parameter is required.
@app.get("/sort")
def sort_patients(sort_by: str = Query(..., description="sort on the basis of first_name,age", example="first_name"),order: str = Query("asc", description="Order of sorting: asc or desc", example="asc")):
    valid_fields = ["first_name", "age"]
    if sort_by not in valid_fields:
        raise HTTPException(status_code=400, detail=f"Invalid sort_by value.Select from {valid_fields}")
    if order not in ["asc", "desc"]:
        raise HTTPException(status_code=400, detail="Invalid sort_by value.Select between asc and desc")
    data = load_data()
    sort_order = True if order == "desc" else False
    sorted_patients = sorted(data.values(), key=lambda x: x.get(sort_by,0), reverse=sort_order)
    return sorted_patients

@app.post("/create")
def create_patient(patient: Patient):
    #load existing data
    data = load_data()
    #check if patient with same id already exists
    if patient.id in data:
        raise HTTPException(status_code=400, detail="Patient with this ID already exists")
    #add new patient to data in dictionary format except id
    data[patient.id] = patient.model_dump(exclude=["id"])
    #write back to json file
    save_data(data)
    return JSONResponse(content={"message": "Patient created successfully"}, status_code=201)

@app.put("/edit/{patient_id}")
def update_patient(patient_id: str,patient_update: PatientUpdate):
    data = load_data()

    if patient_id not in data:
        raise HTTPException(status_code=404, detail="Patient not found")
    
    existing_patient_info = data[patient_id]

    updated_patient_info = patient_update.model_dump(exclude_unset=True)

    for key, value in updated_patient_info.items():
            existing_patient_info[key] = value

    #existing_patient_info -> pydantic object -> updated bmi -> verdict
    patient_pydantic_obj = Patient(id=patient_id, **existing_patient_info)

    #-> Pydantic Object -> Dict
    existing_patient_info = patient_pydantic_obj.model_dump(exclude=["id"])

    #add this dictionary to data
    data[patient_id] = existing_patient_info

    #write back to json file
    save_data(data)

    return JSONResponse(content={"message": "Patient updated successfully"}, status_code=200)
    
@app.delete('/delete/{patient_id}')
def delete_patient(patient_id: str):

    # load data
    data = load_data()

    if patient_id not in data:
        raise HTTPException(status_code=404, detail='Patient not found')
    
    del data[patient_id]

    save_data(data)

    return JSONResponse(status_code=200, content={'message':'patient deleted'})    





    