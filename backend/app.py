from backend.app_factory import create_app
from backend.project_settings import AppSettings


app = create_app()


def main() -> None:
    app.run(
        host=AppSettings.HOST,
        port=AppSettings.PORT,
        debug=AppSettings.DEBUG,
    )


if __name__ == "__main__":
    main()
