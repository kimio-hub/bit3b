from setuptools import find_packages, setup


setup(
    name="bit3b",
    version="0.1.0",
    description="Read-only Beijing Institute of Technology campus CLI for AutoBit.",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    python_requires=">=3.9",
    install_requires=[
        "beautifulsoup4>=4.12",
        "httpx>=0.27",
        "pydantic>=2.7",
        "pycryptodome>=3.20",
        "keyring>=25.0",
        "rich>=13.7",
        "typer>=0.12",
    ],
    extras_require={
        "dev": [
            "pytest>=7.1",
            "respx>=0.21",
        ],
    },
    entry_points={
        "console_scripts": [
            "bit3b=bit3b.cli:app",
        ],
    },
)
