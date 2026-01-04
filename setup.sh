#!/bin/bash
# G.O.A.T Quick Start Script for Linux/macOS

echo "=================================="
echo "G.O.A.T: Autonomous Research Agent"
echo "Quick Start Setup"
echo "=================================="

# Check Python version
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "✓ Python version: $python_version"

# Create virtual environment
echo ""
echo "Setting up virtual environment..."
python3 -m venv venv
source venv/bin/activate
echo "✓ Virtual environment created"

# Install dependencies
echo ""
echo "Installing dependencies..."
pip install -q -r requirements.txt
echo "✓ Dependencies installed"

# Setup configuration
echo ""
echo "Setting up configuration..."
if [ ! -f .env ]; then
    cp .env.example .env
    echo "✓ Created .env file (edit with your API key)"
else
    echo "✓ .env file already exists"
fi

# Create necessary directories
echo ""
echo "Creating directories..."
mkdir -p logs results cache examples
echo "✓ Directories created"

# Final instructions
echo ""
echo "=================================="
echo "Setup Complete!"
echo "=================================="
echo ""
echo "Next steps:"
echo "1. Edit .env and add your GOOGLE_API_KEY"
echo "2. Launch the web UI:"
echo "   streamlit run app.py"
echo ""
echo "Or run CLI:"
echo "   python main.py --query 'Your question here'"
echo ""
echo "For more help:"
echo "   python main.py --help"
echo "   cat README.md"
echo ""
