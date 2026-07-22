"""
Main FastAPI application entry point
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os
from fastapi.staticfiles import StaticFiles
from app.routers import auth, student, instructor, committee, admin

app = FastAPI(title="BAMS API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # for development only; restrict this in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


os.makedirs("uploads", exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")
app.include_router(auth.router)
app.include_router(student.router)
app.include_router(instructor.router)
app.include_router(committee.router)
app.include_router(admin.router)


@app.get("/")
def root():
    return {"message": "BAMS API is running"}