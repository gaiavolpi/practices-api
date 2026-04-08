from bson import ObjectId
from fastapi import FastAPI, Query
import pymongo 
import os 
from pymongo import AsyncMongoClient
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional
from dotenv import load_dotenv
import re 

load_dotenv()  # loads the .env file when running locally

app = FastAPI() # creates the API application 

# Allow Lovable to call this API from the browser
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Connect to MongoDB using the connection string from environment variables
client = AsyncMongoClient(os.environ["MONGODB_URL"],server_api=pymongo.server_api.ServerApi(version="1", strict=True,deprecation_errors=True))
db = client.get_database("UPM")
collection = db.get_collection("Practices")

def parse_years(duration: str):
    """Extracts start and end year from strings like '01/09/2021 to 31/08/2026'"""
    if not duration:
        return None, None
    # Find all 4-digit years in the string
    years = re.findall(r'\b(20\d{2})\b', duration)
    if len(years) >= 2:
        return int(years[0]), int(years[1])
    elif len(years) == 1:
        return int(years[0]), int(years[0])
    return None, None

# ENDPOINT 1: List of all practices (with optional filters)
@app.get("/practices")
async def get_practices(
    funding: Optional[str] = Query(None),
    pghd: Optional[str] = Query(None),
):
    query = {}
    if funding:
        query["Funding Source(s)"] = {"$regex": funding, "$options": "i"}
    if pghd:
        query["PGHD used"] = {"$regex": pghd, "$options": "i"}

    # Run the query and build the list of practices to return
    cursor = collection.find(query)
    practices = []
    async for doc in cursor:
        doc["_id"] = str(doc["_id"])  # Convert ObjectId to string for JSON serialization
        start_year, end_year = parse_years(doc.get("Project Duration", ""))
        doc["start_year"] = start_year
        doc["end_year"] = end_year

        practices.append(doc)

    return practices

# ENDPOINT 2: Single practice detail (for the Detail View)
@app.get("/practices/{practice_id}")
async def get_practice_detail(practice_id: str):
    # Find the single practice using its unique ID
    doc = await collection.find_one({"_id": ObjectId(practice_id)})

    if doc:
        doc["_id"] = str(doc["_id"])
        return doc

    return {"error": "Project not found"}