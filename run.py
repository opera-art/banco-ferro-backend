"""
Run the backend server
"""
import uvicorn
from app.config import get_settings

settings = get_settings()

if __name__ == "__main__":
    print("=" * 60)
    print("Banco de Ferro Backend")
    print("=" * 60)
    print(f"Starting at http://{settings.HOST}:{settings.PORT}")
    print("=" * 60)

    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="info"
    )
