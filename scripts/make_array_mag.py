"""Compatibility entry point; prefer generate.py."""
import sys
from generate import main

if __name__ == "__main__":
    main(["--views", "mag", *sys.argv[1:]])
