# Security Considerations & Mitigations

## Current Security Risks

This setup has several security risks:

1. **Public API Key Usage** - Anyone accessing the site uses your Anthropic API key
2. **No Authentication** - No password protection
3. **No HTTPS** - Unencrypted traffic
4. **Home Network Exposure** - Your router forwards traffic to your Mac
5. **No Rate Limiting** - Potential for abuse/high costs
6. **Public IP Exposure** - Your home IP is visible

## Recommended Mitigations for Demo

### 1. Use Basic Authentication (Quick Fix)

Add password protection to your app by updating the nginx config:

```nginx
# In docker/nginx.conf, add to server block:
auth_basic "Hopkins GPT Demo";
auth_basic_user_file /etc/nginx/.htpasswd;
```

Create password file:
```bash
# Install htpasswd tool
brew install httpd

# Create password file
htpasswd -c .htpasswd demo
# Enter password when prompted (e.g., "demo123")

# Update nginx.conf to use basic auth, rebuild
```

**Pros:** Simple, quick, prevents random access
**Cons:** Password transmitted in plain text without HTTPS

### 2. Limit Demo Time Window

Only expose the site during your demo:

```bash
# Before demo (15 min before)
sudo minikube tunnel

# Immediately after demo
# Press Ctrl+C to stop tunnel
# Remove Route53 record or change TTL to 1 for quick removal
```

**Pros:** Minimizes exposure window
**Cons:** Requires precise timing

### 3. Set Anthropic API Spending Limits

Protect your wallet:

1. Go to Anthropic Console
2. Set usage limits/alerts on your API key
3. Monitor usage during/after demo
4. Rotate API key after demo

**Pros:** Prevents runaway costs
**Cons:** Doesn't prevent initial abuse

### 4. Share Secret URL Subdomain

Instead of ujifusa.org, use a hard-to-guess subdomain:

```bash
# Update ingress to use:
demo-x7k9p2m.ujifusa.org  # Random suffix
```

Then only share this URL with colleagues.

**Pros:** Security through obscurity
**Cons:** Not real security, but reduces random discovery

### 5. Whitelist IP Addresses (Best for Small Group)

If you know your colleagues' IPs, add to nginx:

```nginx
# Allow specific IPs only
allow 203.0.113.0/24;  # Colleague's office network
deny all;
```

**Pros:** Actually secure
**Cons:** Requires knowing IPs, doesn't work for mobile/VPN users

### 6. Use Cloudflare (Recommended Alternative)

Instead of direct port forwarding, use Cloudflare:

Benefits:
- Free DDoS protection
- Can add Cloudflare Access (authentication)
- Hides your home IP
- Can add WAF rules
- Can enable HTTPS easily

See DEPLOYMENT.md Option 1 for Cloudflare Tunnel setup.

## After Demo - Critical Steps

```bash
# 1. Stop minikube tunnel (Ctrl+C)

# 2. Remove Route53 record
# Go to Route53 console and delete the A record

# 3. Remove port forwarding
# Log into router and disable port 80 forwarding

# 4. Rotate your API key (optional but recommended)
# Go to Anthropic console and create new key

# 5. Check for unexpected charges
# Review Anthropic usage logs
```

## For Production Use

If you want to actually use this beyond a demo:

1. **Deploy to Cloud** (AWS/GCP/DigitalOcean)
2. **Add HTTPS** with Let's Encrypt
3. **Implement Authentication** (OAuth, API keys, etc.)
4. **Add Rate Limiting** (per user, per IP)
5. **Set up Monitoring** (logs, alerts)
6. **Use Separate API Keys** per user
7. **Implement RBAC** for different access levels
8. **Regular Security Audits**
9. **WAF and DDoS Protection**
10. **Proper Secrets Management** (AWS Secrets Manager, Vault)

## Risk Assessment

**Demo (1-2 hours exposure):**
- Risk: LOW-MEDIUM
- Likely Cost if Abused: $10-$100
- Recommendation: Basic auth + time-limited exposure

**24/7 Public Access:**
- Risk: HIGH
- Likely Cost if Abused: $$$$ (potentially thousands)
- Recommendation: Don't do this without proper security

## Questions?

**"What if someone DDoS's me?"**
- Your home internet will be slow/unusable
- Stop minikube tunnel to stop it
- Change your public IP if needed (restart router, call ISP)

**"What if someone racks up huge API bills?"**
- Set Anthropic spending limits NOW
- Monitor usage in real-time during demo
- Kill minikube tunnel if you see suspicious activity

**"Can they hack my home network?"**
- Unlikely but possible if app has vulnerabilities
- Keep demo window short
- Close port forwarding immediately after

**"Is this legal/OK?"**
- Yes for demo purposes
- Check your ISP's terms (some prohibit running servers)
- Don't process sensitive/regulated data (HIPAA, PII, etc.)
