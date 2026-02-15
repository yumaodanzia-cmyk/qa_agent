import os
from setuptools import setup, find_packages

setup(
    name="test-case-manager",
    version="0.1.0",
    author="Test Tool Team",
    description="A desktop application for managing test plans and test cases",
    long_description=open("README.md", encoding="utf-8").read()
    if os.path.exists("README.md")
    else "",
    long_description_content_type="text/markdown",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    install_requires=[
        "kivy>=2.1.0",
        "kivymd>=1.1.1",
        "pandas>=1.5.0",
        "pyyaml>=6.0",
        "gitpython>=3.1.30",
        "sqlalchemy>=2.0.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "black>=23.0.0",
            "flake8>=6.0.0",
            "mypy>=1.0.0",
            "pyinstaller>=5.0",
        ]
    },
    python_requires=">=3.8",
    entry_points={
        "console_scripts": [
            "test-tool=main:main",
        ],
    },
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "Intended Audience :: Quality Engineers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: Microsoft :: Windows",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
)
