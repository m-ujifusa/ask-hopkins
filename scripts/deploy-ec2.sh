#!/bin/bash
set -e

# Configuration
REGION="us-east-1"
INSTANCE_TYPE="t3a.medium"  # 2 vCPU, 4GB RAM - ~$0.0376/hr (~$27/month on-demand)
AMI_ID="ami-0030e4319cbf4dbf2"  # Ubuntu 22.04 LTS in us-east-1
KEY_NAME="hopkins-gpt-key"
SECURITY_GROUP_NAME="hopkins-gpt-sg"
DOMAIN="ujifusa.org"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo "======================================="
echo "Deploy Hopkins GPT to AWS EC2 Instance"
echo "======================================="
echo ""

# Check if AWS CLI is configured
if ! aws sts get-caller-identity &> /dev/null; then
    echo -e "${RED}ERROR: AWS CLI not configured${NC}"
    echo "Run: aws configure"
    exit 1
fi

# Check if ANTHROPIC_API_KEY is set
if [ -z "$ANTHROPIC_API_KEY" ]; then
    echo -e "${RED}ERROR: ANTHROPIC_API_KEY environment variable is not set${NC}"
    echo "Set it with: export ANTHROPIC_API_KEY='sk-ant-...'"
    exit 1
fi

echo -e "${YELLOW}Step 1: Creating Key Pair (if needed)${NC}"
if ! aws ec2 describe-key-pairs --key-names "$KEY_NAME" --region "$REGION" &> /dev/null; then
    aws ec2 create-key-pair \
        --key-name "$KEY_NAME" \
        --region "$REGION" \
        --query 'KeyMaterial' \
        --output text > ~/.ssh/${KEY_NAME}.pem
    chmod 400 ~/.ssh/${KEY_NAME}.pem
    echo -e "${GREEN}✓ Key pair created and saved to ~/.ssh/${KEY_NAME}.pem${NC}"
else
    echo -e "${GREEN}✓ Key pair already exists${NC}"
fi

echo ""
echo -e "${YELLOW}Step 2: Creating Security Group${NC}"
SG_ID=$(aws ec2 describe-security-groups \
    --filters "Name=group-name,Values=$SECURITY_GROUP_NAME" \
    --region "$REGION" \
    --query 'SecurityGroups[0].GroupId' \
    --output text 2>/dev/null || echo "None")

if [ "$SG_ID" == "None" ]; then
    SG_ID=$(aws ec2 create-security-group \
        --group-name "$SECURITY_GROUP_NAME" \
        --description "Security group for Hopkins GPT" \
        --region "$REGION" \
        --query 'GroupId' \
        --output text)

    # Allow SSH
    aws ec2 authorize-security-group-ingress \
        --group-id "$SG_ID" \
        --protocol tcp \
        --port 22 \
        --cidr 0.0.0.0/0 \
        --region "$REGION"

    # Allow HTTP
    aws ec2 authorize-security-group-ingress \
        --group-id "$SG_ID" \
        --protocol tcp \
        --port 80 \
        --cidr 0.0.0.0/0 \
        --region "$REGION"

    # Allow HTTPS
    aws ec2 authorize-security-group-ingress \
        --group-id "$SG_ID" \
        --protocol tcp \
        --port 443 \
        --cidr 0.0.0.0/0 \
        --region "$REGION"

    echo -e "${GREEN}✓ Security group created: $SG_ID${NC}"
else
    echo -e "${GREEN}✓ Security group already exists: $SG_ID${NC}"
fi

echo ""
echo -e "${YELLOW}Step 3: Creating User Data Script${NC}"
cat > /tmp/ec2-userdata.sh <<'EOF'
#!/bin/bash
set -e

# Update system
apt-get update
DEBIAN_FRONTEND=noninteractive apt-get upgrade -y

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sh get-docker.sh
usermod -aG docker ubuntu

# Install Docker Compose
curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
chmod +x /usr/local/bin/docker-compose

# Install certbot for SSL
apt-get install -y certbot

# Create 4GB swap file to prevent OOM
fallocate -l 4G /swapfile
chmod 600 /swapfile
mkswap /swapfile
swapon /swapfile
echo "/swapfile swap swap defaults 0 0" >> /etc/fstab

echo "EC2 setup complete!"
EOF

echo -e "${GREEN}✓ User data script created${NC}"

echo ""
echo -e "${YELLOW}Step 4: Launching On-Demand Instance${NC}"

# Launch on-demand instance
INSTANCE_ID=$(aws ec2 run-instances \
    --image-id "$AMI_ID" \
    --instance-type "$INSTANCE_TYPE" \
    --key-name "$KEY_NAME" \
    --security-group-ids "$SG_ID" \
    --user-data file:///tmp/ec2-userdata.sh \
    --block-device-mappings "[{
        \"DeviceName\": \"/dev/sda1\",
        \"Ebs\": {
            \"VolumeSize\": 20,
            \"VolumeType\": \"gp3\",
            \"DeleteOnTermination\": true
        }
    }]" \
    --region "$REGION" \
    --query 'Instances[0].InstanceId' \
    --output text)

echo -e "${GREEN}✓ Instance launched: $INSTANCE_ID${NC}"

# Tag the instance
aws ec2 create-tags \
    --resources "$INSTANCE_ID" \
    --tags Key=Name,Value=hopkins-gpt \
    --region "$REGION"

echo -e "${GREEN}✓ Instance tagged${NC}"

# Wait for instance to be running
echo "Waiting for instance to be running..."
aws ec2 wait instance-running \
    --instance-ids "$INSTANCE_ID" \
    --region "$REGION"

# Get public IP
PUBLIC_IP=$(aws ec2 describe-instances \
    --instance-ids "$INSTANCE_ID" \
    --region "$REGION" \
    --query 'Reservations[0].Instances[0].PublicIpAddress' \
    --output text)

echo -e "${GREEN}✓ Instance is running!${NC}"
echo "  Instance ID: $INSTANCE_ID"
echo "  Public IP: $PUBLIC_IP"

echo ""
echo -e "${YELLOW}Step 5: Waiting for instance to be ready (60s)...${NC}"
sleep 60

echo ""
echo "======================================="
echo -e "${GREEN}EC2 Instance Created Successfully!${NC}"
echo "======================================="
echo ""
echo "Instance Details:"
echo "  ID: $INSTANCE_ID"
echo "  Public IP: $PUBLIC_IP"
echo "  SSH Key: ~/.ssh/${KEY_NAME}.pem"
echo ""
echo "Next Steps:"
echo ""
echo "1. Update Route53 to point to this IP:"
echo "   - Go to Route53 Console"
echo "   - Update A record for $DOMAIN to: $PUBLIC_IP"
echo ""
echo "2. Deploy your application:"
echo "   ./deploy-to-instance.sh $PUBLIC_IP"
echo ""
echo "3. SSH to instance:"
echo "   ssh -i ~/.ssh/${KEY_NAME}.pem ubuntu@$PUBLIC_IP"
echo ""
echo "Estimated cost: ~\$27/month (on-demand instance)"
echo ""

# Save instance info
echo "$INSTANCE_ID" > .ec2-instance-id
echo "$PUBLIC_IP" > .ec2-public-ip

echo "Instance info saved to .ec2-instance-id and .ec2-public-ip"
