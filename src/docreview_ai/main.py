from fastapi import FastAPI
from docreview_ai.api.routes import router

app = FastAPI()
app.include_router(router)