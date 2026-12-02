from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from src.preprocess import preprocess_and_vectorize


app = FastAPI(
    title="ChromaPath API",
    version="0.1.0",
)

from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


ALLOWED_EXTENSIONS = {
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
}


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "ChromaPath API",
    }


@app.post("/vectorize")
async def vectorize(file: UploadFile = File(...)):
    filename = file.filename or "image"
    extension = Path(filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Formato não suportado. Use PNG, JPG, JPEG ou WEBP.",
        )

    image_bytes = await file.read()
    await file.close()

    if not image_bytes:
        raise HTTPException(
            status_code=400,
            detail="O arquivo enviado está vazio.",
        )

    try:
        with TemporaryDirectory(prefix="chromapath-api-") as temp_directory:
            temp_path = Path(temp_directory)

            input_path = temp_path / f"input{extension}"
            output_path = temp_path / "output.svg"

            input_path.write_bytes(image_bytes)

            result_path = preprocess_and_vectorize(
                input_path,
                output_path,
            )

            svg = result_path.read_text(encoding="utf-8")

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Erro ao vetorizar a imagem: {error}",
        ) from error

    return {
        "filename": f"{Path(filename).stem}.svg",
        "svg": svg,
    }