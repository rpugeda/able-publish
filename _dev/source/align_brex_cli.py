"""Entry point for Evaluate-cli.exe."""
import sys

sys.dont_write_bytecode = True

from able.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
