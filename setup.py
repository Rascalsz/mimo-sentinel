from setuptools import setup, find_packages

setup(
    name="mimo-sentinel",
    version="0.1.0",
    author="Rascalsz",
    author_email="akashi.fahrengart@gmail.com",
    description="Real-time crypto threat detection powered by Xiaomi MiMo AI",
    long_description=open("README.md").read(),
    long_description_content_type="text/markdown",
    url="https://github.com/Rascalsz/mimo-sentinel",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    python_requires=">=3.11",
    install_requires=[
        "fastapi>=0.104.0",
        "uvicorn>=0.24.0",
        "web3>=6.11.0",
        "httpx>=0.25.0",
        "pyyaml>=6.0",
        "pydantic>=2.5.0",
        "aioredis>=2.0.0",
    ],
    extras_require={
        "dev": ["pytest>=7.4.0", "pytest-asyncio>=0.21.0", "ruff>=0.1.0"],
        "telegram": ["aiogram>=3.0.0"],
    },
    entry_points={
        "console_scripts": [
            "mimo-sentinel=mimo_sentinel.cli:main",
        ],
    },
    classifiers=[
        "Programming Language :: Python :: 3.11",
        "Topic :: Security",
        "Topic :: Office/Business :: Financial",
        "License :: OSI Approved :: MIT License",
    ],
    topics=["defi", "ai", "security", "blockchain", "mimo", "threat-detection", "multi-agent"],
)
