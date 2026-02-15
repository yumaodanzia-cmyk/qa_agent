# Test Plan & Test Case Manager

A desktop application for creating, managing, and exporting test plans (Markdown) and test cases (JSON) following ISTQB standards.

## Features

- **Test Plan Management**: Create and edit test plans in Markdown format with ISTQB-compliant templates
- **Test Case Management**: Manage test cases with full ISTQB field support, stored in JSON format
- **Import/Export**: Support for multiple formats (Excel, CSV, YAML, JSON, Markdown)
- **Version Control**: Built-in Git integration for tracking changes
- **Collaboration**: Local network sharing and export packages
- **Search & Filter**: Advanced search capabilities with filtering and tagging
- **Reporting**: Test coverage and execution status statistics

## Installation

### Prerequisites
- Python 3.8 or higher
- Git (for version control features)

### Setup
1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd test-tool
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Run the application:
   ```bash
   python main.py
   ```

## Project Structure

```
test-tool/
├── src/                    # Source code
│   ├── gui/               # Kivy GUI components
│   ├── core/              # Business logic and models
│   └── storage/           # Data persistence layer
├── resources/             # Static assets
├── tests/                 # Test suites
└── docs/                  # Documentation
```

## Data Formats

### Test Plan (Markdown)
Test plans follow ISTQB standards with sections for objectives, scope, strategy, resources, schedule, and risks.

### Test Case (JSON)
Test cases include ISTQB-standard fields: ID, name, objective, preconditions, test steps, expected results, priority, module, author, and dates.

## Development

### Running Tests
```bash
pytest tests/
```

### Code Style
```bash
black src/
flake8 src/
mypy src/
```

### Building Executable
```bash
pyinstaller --name="TestTool" --windowed main.py
```

## License

MIT License