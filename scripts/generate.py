#!/usr/bin/env python3
"""Resolve a family or array and emit views or settings for Make."""
from pathlib import Path

from generator.config import load_config
from generator.outputs import generate
from generator.topologies import TOPOLOGIES



def build():
    c = load_config("build/config.yaml", "technologies")
    generate(c, TOPOLOGIES["generic-column"], Path("build"), ["mag", "v", "nl", "lib"])


def main():
    build()


if __name__ == "__main__":
    main()
