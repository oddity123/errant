"""Run the ERRANT HTTP service: python -m service"""

import uvicorn


def main() -> None:
    uvicorn.run(
        "service.app:app",
        host="0.0.0.0",
        port=8000,
        factory=False,
    )


if __name__ == "__main__":
    main()
