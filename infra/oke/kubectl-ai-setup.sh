#!/bin/bash
set -e

echo "=== kubectl-ai Setup ==="
echo ""

# Check if kubectl is installed
if ! command -v kubectl &> /dev/null; then
    echo "Error: kubectl not found. Please install kubectl first."
    exit 1
fi

# Detect OS and architecture
OS=$(uname -s | tr '[:upper:]' '[:lower:]')
ARCH=$(uname -m)

case $ARCH in
    x86_64)
        ARCH="amd64"
        ;;
    aarch64|arm64)
        ARCH="arm64"
        ;;
    *)
        echo "Unsupported architecture: $ARCH"
        exit 1
        ;;
esac

echo "Detected OS: $OS"
echo "Detected Architecture: $ARCH"
echo ""

# Download kubectl-ai
echo "Downloading kubectl-ai..."
KUBECTL_AI_VERSION="v0.0.9"
DOWNLOAD_URL="https://github.com/sozercan/kubectl-ai/releases/download/${KUBECTL_AI_VERSION}/kubectl-ai_${OS}_${ARCH}.tar.gz"

curl -sL "$DOWNLOAD_URL" -o kubectl-ai.tar.gz

# Extract and install
echo "Installing kubectl-ai..."
tar xzf kubectl-ai.tar.gz
chmod +x kubectl-ai
sudo mv kubectl-ai /usr/local/bin/

# Cleanup
rm kubectl-ai.tar.gz

# Verify installation
echo ""
echo "Verifying installation..."
kubectl ai version

echo ""
echo "✓ kubectl-ai installed successfully!"
echo ""
echo "Usage examples:"
echo "  kubectl ai \"why is my pod crashing?\""
echo "  kubectl ai \"show me pods with high memory usage\""
echo "  kubectl ai \"list all services in default namespace\""
echo ""
echo "Note: kubectl-ai requires OpenAI API key"
echo "Set: export OPENAI_API_KEY=your-key"
