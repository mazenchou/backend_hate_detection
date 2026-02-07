# app/main.py
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from app.api.v1.endpoints import router as v1_router
from datetime import datetime

app = FastAPI(
    title="RespectRewrite AI",
    description="Transform hate speech into respectful dialogue using generative AI",
    version="0.1.0",
    docs_url="/docs",
    openapi_url="/openapi.json"
)

# ==================== CORS SETTINGS ====================
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==================== ROOT & HEALTH ENDPOINTS ====================
@app.get("/")
async def root():
    """Root endpoint - shows API is working"""
    return {
        "service": "RespectRewrite AI API",
        "version": "0.1.0",
        "status": "online",
        "timestamp": datetime.now().isoformat(),
        "endpoints": {
            "rewrite": "POST /v1/rewrite",
            "chat": "POST /v1/chat",
            "health": "GET /health",
            "docs": "GET /docs",
            "openapi": "GET /openapi.json"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat()
    }

# Include your router
app.include_router(v1_router, prefix="/v1")

# ==================== ERROR HANDLERS ====================
# FIXED: Proper error handlers that return JSONResponse, not dict

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": "Not Found" if exc.status_code == 404 else "HTTP Error",
            "message": exc.detail,
            "available_endpoints": [
                "GET /",
                "GET /health",
                "GET /docs",
                "POST /v1/rewrite",
                "POST /v1/chat"
            ]
        }
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={
            "error": "Validation Error",
            "details": exc.errors()
        }
    )

@app.exception_handler(404)
async def not_found_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=404,
        content={
            "error": "Endpoint not found",
            "available_endpoints": [
                "GET /",
                "GET /health",
                "GET /docs",
                "POST /v1/rewrite",
                "POST /v1/chat"
            ]
        }
    )

# ==================== FAVICON HANDLER ====================
@app.get("/favicon.ico")
async def favicon():
    # Return empty response or a default favicon
    return JSONResponse(
        content={"message": "No favicon configured"},
        status_code=200
    )