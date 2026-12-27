import argparse
import sys

from fotoblitz import __version__


def install_error_log() -> None:
    """Erros inesperados vão para %APPDATA%\\FotoBlitz\\erros.txt (o .exe não tem console)."""
    import datetime
    import traceback

    from fotoblitz import config

    previous = sys.excepthook

    def hook(exc_type, exc, tb):
        try:
            config.config_dir().mkdir(parents=True, exist_ok=True)
            with open(config.config_dir() / "erros.txt", "a", encoding="utf-8") as f:
                f.write(f"--- {datetime.datetime.now():%d/%m/%Y %H:%M:%S}  FotoBlitz {__version__}\n")
                f.write("".join(traceback.format_exception(exc_type, exc, tb)))
        except OSError:
            pass
        if previous is not None and sys.stderr is not None:
            try:
                previous(exc_type, exc, tb)
            except Exception:
                pass

    sys.excepthook = hook


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="fotoblitz", description="Revise milhares de fotos em minutos.")
    parser.add_argument("--version", action="store_true", help="mostra a versão e sai")
    parser.add_argument("--diagnostico", nargs="?", const="", metavar="ARQUIVO",
                        help="confere se tudo funciona neste PC e grava um relatório")
    args = parser.parse_args(argv)
    if args.version:
        print(f"FotoBlitz {__version__}")
        return 0
    if args.diagnostico is not None:
        from fotoblitz.diagnostico import run as diagnose

        return diagnose(args.diagnostico or None)
    install_error_log()
    from fotoblitz.ui.app import run

    return run()


if __name__ == "__main__":
    sys.exit(main())
