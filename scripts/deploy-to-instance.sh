#!/bin/bash
set -e

# Get instance IP
if [ -f .ec2-public-ip ]; then
    INSTANCE_IP=$(cat .ec2-public-ip)
else
    INSTANCE_IP="$1"
fi

if [ -z "$INSTANCE_IP" ]; then
    echo "ERROR: No instance IP provided"
    echo "Usage: ./deploy-to-instance.sh <instance-ip>"
    echo "Or run deploy-ec2.sh first to create instance"
    exit 1
fi

KEY_FILE="$HOME/.ssh/hopkins-gpt-key.pem"
SSH_USER="ubuntu"

# Load .env file if it exists
if [ -f .env ]; then
    export $(grep -v '^#' .env | grep -v '^$' | xargs)
fi

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo "======================================="
echo "Deploying to EC2 Instance: $INSTANCE_IP"
echo "======================================="
echo ""

# Check if ANTHROPIC_API_KEY is set
if [ -z "$ANTHROPIC_API_KEY" ]; then
    echo "ERROR: ANTHROPIC_API_KEY environment variable is not set"
    echo "Set it with: export ANTHROPIC_API_KEY='sk-ant-...'"
    exit 1
fi

# Check if OPENAI_API_KEY is set
if [ -z "$OPENAI_API_KEY" ]; then
    echo "ERROR: OPENAI_API_KEY environment variable is not set"
    echo "Set it with: export OPENAI_API_KEY='sk-...'"
    exit 1
fi

echo -e "${YELLOW}Step 1: Creating deployment package${NC}"
# Create a temporary directory
TEMP_DIR=$(mktemp -d)
trap "rm -rf $TEMP_DIR" EXIT

# Copy necessary files
cp docker-compose.yml "$TEMP_DIR/"
cp -r docker "$TEMP_DIR/"
cp -r frontend "$TEMP_DIR/"
cp -r orchestrator "$TEMP_DIR/"
cp -r ingestion "$TEMP_DIR/"
cp -r shared "$TEMP_DIR/"
cp -r docs "$TEMP_DIR/"

# Create .env file
cat > "$TEMP_DIR/.env" <<EOF
ANTHROPIC_API_KEY=$ANTHROPIC_API_KEY
OPENAI_API_KEY=$OPENAI_API_KEY
EOF

# Create tarball
tar -czf /tmp/hopkins-gpt-deploy.tar.gz -C "$TEMP_DIR" .

echo -e "${GREEN}✓ Deployment package created${NC}"

echo ""
echo -e "${YELLOW}Step 2: Uploading to EC2${NC}"
scp -i "$KEY_FILE" \
    -o StrictHostKeyChecking=no \
    -o UserKnownHostsFile=/dev/null \
    /tmp/hopkins-gpt-deploy.tar.gz \
    ${SSH_USER}@${INSTANCE_IP}:/tmp/

echo -e "${GREEN}✓ Files uploaded${NC}"

echo ""
echo -e "${YELLOW}Step 3: Deploying on EC2${NC}"
ssh -i "$KEY_FILE" \
    -o StrictHostKeyChecking=no \
    -o UserKnownHostsFile=/dev/null \
    ${SSH_USER}@${INSTANCE_IP} << 'ENDSSH'
set -e

# Extract deployment
mkdir -p ~/hopkins-gpt
cd ~/hopkins-gpt
tar -xzf /tmp/hopkins-gpt-deploy.tar.gz

# Stop existing containers
docker-compose down 2>/dev/null || true

# Build and start services
docker-compose build --no-cache
docker-compose up -d

# Wait for services to start
echo "Waiting for services to start..."
sleep 10

# Check status
docker-compose ps

echo ""
echo "Deployment complete!"
echo "Services should be available at http://$(curl -s ifconfig.me)"
ENDSSH

echo ""
echo "======================================="
echo -e "${GREEN}Deployment Complete!${NC}"
echo "======================================="
echo ""
echo "Your app is now running at:"
echo "  http://$INSTANCE_IP"
echo ""
echo "Update Route53 to point ujifusa.org to: $INSTANCE_IP"
echo ""
echo "Useful commands:"
echo "  SSH to instance:"
echo "    ssh -i ~/.ssh/hopkins-gpt-key.pem ubuntu@$INSTANCE_IP"
echo ""
echo "  Check logs:"
echo "    ssh -i ~/.ssh/hopkins-gpt-key.pem ubuntu@$INSTANCE_IP"
echo "    cd ~/hopkins-gpt && docker-compose logs -f"
echo ""
echo "  Restart services:"
echo "    ssh -i ~/.ssh/hopkins-gpt-key.pem ubuntu@$INSTANCE_IP"
echo "    cd ~/hopkins-gpt && docker-compose restart"
echo ""
