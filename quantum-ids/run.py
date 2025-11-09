"""
Main entry point for Quantum IDS application.
"""

import uvicorn
import sys
import os

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))


def main():
    """Run the Quantum IDS API server."""
    print("=" * 60)
    print("Quantum Neural Network IDS")
    print("Real-Time Network Intrusion Detection System")
    print("=" * 60)
    print("\nStarting API server...")
    print("Dashboard will be available at: http://localhost:8000")
    print("API documentation at: http://localhost:8000/docs")
    print("\nPress CTRL+C to stop the server")
    print("=" * 60)
    
    # Run the FastAPI application
    uvicorn.run(
        "src.api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
        log_level="info"
    )


if __name__ == "__main__":
    main()
