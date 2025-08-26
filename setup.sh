#!/bin/bash
# AD Lab Setup Script

set -e

echo "Setting up AD Lab..."

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check prerequisites
check_prerequisites() {
    print_status "Checking prerequisites..."

    # Check Python
    if ! command -v python3 &> /dev/null; then
        print_error "Python 3 is not installed"
        exit 1
    fi

    # Check if Poetry is installed
    if ! command -v poetry &> /dev/null; then
        print_warning "Poetry is not installed. Installing now..."
        curl -sSL https://install.python-poetry.org | python3 -
        print_success "Poetry installed"
    else
        print_success "Poetry is already installed"
    fi

    # Check Azure CLI
    if ! command -v az &> /dev/null; then
        print_warning "Azure CLI is not installed. Please install it manually:"
        print_warning "  https://docs.microsoft.com/en-us/cli/azure/install-azure-cli"
    else
        print_success "Azure CLI is installed"
    fi

    # Check Terraform
    if ! command -v terraform &> /dev/null; then
        print_warning "Terraform is not installed. Please install it manually:"
        print_warning "  https://www.terraform.io/downloads"
    else
        print_success "Terraform is installed"
    fi

    # Check Ansible
    if ! command -v ansible &> /dev/null; then
        print_warning "Ansible is not installed. Please install it manually:"
        print_warning "  https://docs.ansible.com/ansible/latest/installation_guide/intro_installation.html"
    else
        print_success "Ansible is installed"
    fi

    # Check SSH key
    if [ ! -f ~/.ssh/id_rsa.pub ]; then
        print_warning "SSH public key not found at ~/.ssh/id_rsa.pub"
        print_status "Generating SSH key pair..."
        ssh-keygen -t rsa -b 4096 -f ~/.ssh/id_rsa -N ""
        print_success "SSH key pair generated"
    else
        print_success "SSH key found"
    fi
}

# Install dependencies
install_dependencies() {
    print_status "Installing Python dependencies..."
    poetry install
    print_success "Dependencies installed"
}

# Setup Azure prerequisites
setup_azure() {
    print_status "Setting up Azure prerequisites..."

    # Check Azure login
    if ! az account show &> /dev/null; then
        print_warning "Not logged into Azure. Please run: az login"
        print_status "Attempting to login now..."
        az login
    else
        print_success "Already logged into Azure"
    fi

    # Accept marketplace terms for Windows 11
    print_status "Accepting marketplace terms for Windows 11..."
    if az vm image terms accept --publisher MicrosoftWindowsDesktop --offer windows-11 --plan win11-24h2-pro &> /dev/null; then
        print_success "Windows 11 marketplace terms accepted"
    else
        print_warning "Failed to accept marketplace terms (may already be accepted)"
    fi
}

# Setup configuration
setup_configuration() {
    print_status "Setting up configuration..."

    # Create .env file if it doesn't exist
    if [ ! -f ".env" ]; then
        print_status "Creating .env file..."
        cp config-example.env .env
        print_warning "Please edit .env file with your desired values"
        print_warning "IMPORTANT: Change ADMIN_PASSWORD to a secure password!"
    else
        print_success ".env file already exists"
    fi
}

# Install pre-commit hooks
install_hooks() {
    print_status "Installing pre-commit hooks..."
    poetry run pre-commit install
    print_success "Pre-commit hooks installed"
}

# Display completion message
display_completion() {
    echo ""
    print_success "AD Lab setup completed!"
    echo ""
    echo "Prerequisites checked"
    echo "Dependencies installed"
    echo "Azure prerequisites configured"
    echo "Configuration files created"
    echo "Pre-commit hooks installed"
    echo ""
    echo "Next steps:"
    echo "1. Edit .env file with your Azure configuration"
    echo "2. Run: poetry run python -m ad_lab.cli validate"
    echo "3. Run: poetry run python -m ad_lab.cli deploy"
    echo ""
    echo "Available commands:"
    echo "  poetry run python -m ad_lab.cli deploy    # Deploy the lab"
    echo "  poetry run python -m ad_lab.cli status    # Check status"
    echo "  poetry run python -m ad_lab.cli connect   # Show connection info"
    echo "  poetry run python -m ad_lab.cli destroy   # Destroy the lab"
    echo ""
    echo "Configuration:"
    echo "  - Edit .env file to change settings"
    echo "  - terraform.tfvars will be auto-generated from .env"
    echo ""
}

# Main execution
main() {
    echo "=== AD Lab Setup Script ==="
    echo ""

    check_prerequisites
    install_dependencies
    setup_azure
    setup_configuration
    install_hooks
    display_completion
}

# Run main function
main "$@"
