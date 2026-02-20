# Deploy Hopkins GPT to AWS EC2 Spot Instance

Cost: **~$6-10/month** for a t3a.medium spot instance (2 vCPU, 4GB RAM)

## Prerequisites

1. **AWS Account** - Sign up at https://aws.amazon.com
2. **AWS CLI installed and configured:**
   ```bash
   brew install awscli
   aws configure
   # Enter your AWS Access Key ID, Secret Access Key, and region (us-east-1)
   ```

3. **Anthropic API Key:**
   ```bash
   export ANTHROPIC_API_KEY='sk-ant-your-key-here'
   ```

## Quick Start

### Step 1: Create EC2 Instance

```bash
chmod +x deploy-ec2.sh deploy-to-instance.sh
./deploy-ec2.sh
```

This will:
- Create a key pair (saved to `~/.ssh/hopkins-gpt-key.pem`)
- Create a security group (allows HTTP, HTTPS, SSH)
- Launch a t3a.medium spot instance (~$0.04/hr)
- Install Docker and Docker Compose
- Return the public IP address

**Output example:**
```
Instance Details:
  ID: i-0123456789abcdef0
  Public IP: 54.123.45.67
```

### Step 2: Deploy Your Application

```bash
./deploy-to-instance.sh
```

This will:
- Package your application
- Upload to EC2
- Build Docker images
- Start all services

### Step 3: Update Route53

1. Go to [AWS Route53 Console](https://console.aws.amazon.com/route53)
2. Click "Hosted zones" → "ujifusa.org"
3. Edit or create A record:
   - Name: ujifusa.org
   - Type: A
   - Value: **<your-ec2-public-ip>** (from Step 1)
   - TTL: 60

### Step 4: Test

Wait 2-5 minutes for DNS propagation:

```bash
# Check DNS
dig ujifusa.org +short

# Should return your EC2 IP

# Test the site
curl http://ujifusa.org
# Or visit in browser
open http://ujifusa.org
```

## Managing Your Instance

### SSH to Instance

```bash
ssh -i ~/.ssh/hopkins-gpt-key.pem ubuntu@$(cat .ec2-public-ip)
```

### View Logs

```bash
ssh -i ~/.ssh/hopkins-gpt-key.pem ubuntu@$(cat .ec2-public-ip)
cd ~/hopkins-gpt
docker-compose logs -f
```

### Restart Services

```bash
ssh -i ~/.ssh/hopkins-gpt-key.pem ubuntu@$(cat .ec2-public-ip)
cd ~/hopkins-gpt
docker-compose restart
```

### Update Code

After making changes locally:

```bash
./deploy-to-instance.sh
```

### Stop Instance (Save Money)

```bash
# Get instance ID
INSTANCE_ID=$(cat .ec2-instance-id)

# Stop instance (pay only for storage ~$3/month)
aws ec2 stop-instances --instance-ids $INSTANCE_ID --region us-east-1

# Start again later
aws ec2 start-instances --instance-ids $INSTANCE_ID --region us-east-1

# Get new IP after starting
aws ec2 describe-instances \
    --instance-ids $INSTANCE_ID \
    --region us-east-1 \
    --query 'Reservations[0].Instances[0].PublicIpAddress' \
    --output text
```

**Note:** Public IP changes when you stop/start. Update Route53 with new IP.

### Terminate Instance (Delete Everything)

```bash
INSTANCE_ID=$(cat .ec2-instance-id)
aws ec2 terminate-instances --instance-ids $INSTANCE_ID --region us-east-1
rm .ec2-instance-id .ec2-public-ip
```

## Adding HTTPS (Free SSL)

Once DNS is working, add free SSL with Let's Encrypt:

```bash
ssh -i ~/.ssh/hopkins-gpt-key.pem ubuntu@$(cat .ec2-public-ip)

# Install certbot (already installed by setup script)
sudo certbot certonly --standalone -d ujifusa.org

# Update nginx config to use SSL
# (You'll need to modify docker/nginx.conf and redeploy)
```

## Cost Breakdown

**Spot Instance (t3a.medium):**
- On-Demand: $0.0376/hour = ~$27/month
- Spot Price: ~$0.01-0.02/hour = ~$6-15/month
- Average: **~$8/month**

**Storage (30GB gp3):**
- $0.08/GB/month = **$2.40/month**

**Data Transfer:**
- First 100GB free
- Minimal for demo usage

**Total: ~$10-12/month**

## Troubleshooting

### Can't SSH to instance

```bash
# Check security group
aws ec2 describe-security-groups \
    --group-names hopkins-gpt-sg \
    --region us-east-1

# Should show port 22 open
```

### Services not starting

```bash
ssh -i ~/.ssh/hopkins-gpt-key.pem ubuntu@$(cat .ec2-public-ip)
cd ~/hopkins-gpt

# Check Docker
sudo systemctl status docker

# Check containers
docker-compose ps

# View logs
docker-compose logs
```

### Spot instance terminated

Spot instances can be interrupted (rare). To prevent this:

**Option 1:** Use On-Demand instead
- Edit `deploy-ec2.sh`
- Change `request-spot-instances` to `run-instances`
- Cost: ~$27/month instead of ~$8/month

**Option 2:** Use Spot Fleet with fallback
- More complex, see AWS documentation

### Instance IP changed

After stop/start, public IP changes:

```bash
# Get new IP
INSTANCE_ID=$(cat .ec2-instance-id)
NEW_IP=$(aws ec2 describe-instances \
    --instance-ids $INSTANCE_ID \
    --region us-east-1 \
    --query 'Reservations[0].Instances[0].PublicIpAddress' \
    --output text)

# Update Route53 with new IP
echo $NEW_IP > .ec2-public-ip
```

**To get a fixed IP:** Use Elastic IP (~$3.65/month when instance is stopped)

## Comparison to Other Options

| Option | Cost/Month | Setup Time | Pros | Cons |
|--------|------------|------------|------|------|
| **EC2 Spot** | **$8-12** | 10 min | Cheap, full control | Can be interrupted |
| EC2 On-Demand | $27-30 | 10 min | Reliable | More expensive |
| Lightsail | $20 | 5 min | Simple, predictable | Less flexible |
| DigitalOcean | $24 | 5 min | Simple, great docs | Slightly more expensive |
| Local (Minikube) | $0 | Complex | Free | Router config, no 24/7 |

## Security Considerations

This setup is more secure than local:
- ✅ Isolated from home network
- ✅ AWS firewall (security groups)
- ✅ Can add HTTPS easily
- ⚠️ Still need authentication for production use

See SECURITY.md for authentication options.
