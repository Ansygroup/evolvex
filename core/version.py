from importlib.metadata import PackageNotFoundError, version


def get_version() -> str:
    try:
        return version("evolvex")
    except PackageNotFoundError:
        return "0.0.0+local"
