import os
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

# Import your Gemini functions
from gemini_processor import generate_schematic_data, create_schematic_diagram

app = FastAPI(title="Crowd Management Layout API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = "uploads"
PROCESSED_DIR = "processed"
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(PROCESSED_DIR, exist_ok=True)

@app.get("/")
def home():
    return {"message": "Backend is running successfully!"}

@app.post("/upload-image")
async def upload_and_process_image(file: UploadFile = File(...)):
    original_file_path = os.path.join(UPLOAD_DIR, file.filename)
    output_schematic_path = os.path.join(PROCESSED_DIR, f"schematic_{file.filename}")

    try:
        with open(original_file_path, "wb") as buffer:
            contents = await file.read()
            buffer.write(contents)

        print(f"File '{file.filename}' saved. Starting Gemini processing...")
        layout_data = generate_schematic_data(original_file_path)

        if not layout_data:
            raise HTTPException(status_code=500, detail="Failed to generate schematic data from the API.")

        print("Data received. Creating schematic diagram...")
        create_schematic_diagram(layout_data, output_schematic_path)
        
        print("Schematic created. Sending response.")
        return FileResponse(output_schematic_path)

    except Exception as e:
        print(f"An error occurred in the main endpoint: {e}")
        raise HTTPException(status_code=500, detail=f"An error occurred: {str(e)}")