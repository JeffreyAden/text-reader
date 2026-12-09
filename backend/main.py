import os
import time  # measure how long the OCR takes
from contextlib import asynccontextmanager # turns a generator into an async context manager. In other words, it allows you to use the "async with" statement with a generator function.

from fastapi import FastAPI, File, HTTPException, UploadFile # marks a parameter as coming from multipart/form data, raises an HTTP exception with a given status code and detail message, and represents an uploaded file.
from fastapi.middleware.cors import CORSMiddleware  # browser cross-origin requests, allowing you to specify which origins are allowed to access your API.
from pydantic import BaseModel # base class for the response schemas, providing data validation and serialization capabilities.

import ocr_engine # import module only works because ocr_engine.py is in the same directory as main.py. If it were in a subdirectory, you would need to use a relative import like from . import ocr_engine.


class Line(BaseModel):
    text: str
    confidence: float
    box: list[int]


class ReadResponse(BaseModel):
    lines: list[Line]
    seconds: float

# two classes above describe the shape of the JSON response that the /read endpoint will return. The Line class represents a single line of text detected in the image, including the text itself, the confidence score, and the bounding box coordinates. The ReadResponse class contains a list of Line objects and the time taken to perform OCR.

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Loading OCR engine...")
    ocr_engine.load_engine()
    print("OCR engine ready.")
    yield

# The decorator above defines the lifespan of the FastAPI application. It loads the OCR engine when the application starts and ensures that it is ready to handle requests. 

app = FastAPI(title="Text Reader API", lifespan=lifespan)
# App creation with the title appearing in the OpenAPI documentation. The lifespan parameter is set to the lifespan function defined above, which will be called when the application starts and stops.

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)
# The middleware above allows cross-origin requests from the specified origins, enabling the frontend application running on those addresses to access the API without encountering CORS issues. THe CORSMiddleware handles the necessary headers and preflight requests to ensure smooth communication between the frontend and backend.

@app.get("/health")
def health():
    return {"status": "ok"}
# The /health endpoint is a simple health check that returns a JSON response indicating that the API is running and healthy.


@app.post("/read", response_model=ReadResponse)
def read(file: UploadFile = File(...)):
    if file.content_type and not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Please upload an image file.")
    data = file.file.read()
    if not data:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")
    suffix = os.path.splitext(file.filename or "")[1] or ".jpg"
    start = time.time()
    try:
        lines = ocr_engine.recognize(data, suffix)
    except Exception as error:
        raise HTTPException(status_code=500, detail=f"OCR failed: {error}")
    return {"lines": lines, "seconds": round(time.time() - start, 2)}

# The /read endpoint is the main functionality of the API. It accepts an image file upload, checks if the file is a valid image, reads the file data, and then calls the OCR engine to recognize text in the image. The recognized lines are returned in a structured JSON response along with the time taken to perform OCR. If any errors occur during processing, appropriate HTTP exceptions are raised with relevant status codes and messages.