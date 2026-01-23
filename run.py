"""
Script para rodar o backend do Banco de Ferro.
"""
import uvicorn
from app.config import get_settings

settings = get_settings()

if __name__ == "__main__":
    print("=" * 60)
    print("Banco de Ferro de Braavos - Backend")
    print("Valar Morghulis")
    print("=" * 60)
    print(f"Iniciando em http://{settings.HOST}:{settings.PORT}")
    print(f"ADK Proxy -> {settings.ADK_URL}")
    print("=" * 60)

    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="info"
    )
