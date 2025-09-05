# Trip Planner Agent - Deployment Guide

This guide covers different deployment options for the Trip Planner Agent application.

## Prerequisites

- Docker and Docker Compose installed
- Environment variables configured
- SSL certificates (for production HTTPS)

## Environment Configuration

Create a `.env` file in the project root with the following variables:

```bash
# API Keys
OPENAI_API_KEY=your_openai_api_key
AMADEUS_API_KEY=your_amadeus_api_key
AMADEUS_API_SECRET=your_amadeus_api_secret
OPENWEATHER_API_KEY=your_openweather_api_key
STRIPE_API_KEY=your_stripe_api_key
TWILIO_ACCOUNT_SID=your_twilio_account_sid
TWILIO_AUTH_TOKEN=your_twilio_auth_token

# Database (for production)
POSTGRES_PASSWORD=secure_password_here

# Security
JWT_SECRET=your_jwt_secret_key
```

## Development Deployment

### Quick Start with SQLite

```bash
# Start development environment
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

This will start:
- Backend API on http://localhost:8000
- Frontend on http://localhost:3000
- Redis for caching on port 6379

### With PostgreSQL

```bash
# Start with PostgreSQL profile
docker-compose --profile production up -d
```

## Production Deployment

### Using Docker Compose

```bash
# Build and start production services
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d

# Scale backend services
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d --scale backend=3

# View production logs
docker-compose -f docker-compose.yml -f docker-compose.prod.yml logs -f
```

### SSL Configuration

1. Place your SSL certificates in the `ssl/` directory:
   ```
   ssl/
   ├── cert.pem
   └── key.pem
   ```

2. Uncomment the HTTPS server block in `nginx.conf`

3. Update the server_name with your domain

4. Restart the nginx service:
   ```bash
   docker-compose restart nginx
   ```

## Cloud Deployment Options

### AWS Deployment

#### Using ECS with Fargate

```bash
# Install AWS CLI and configure credentials
aws configure

# Create ECS cluster
aws ecs create-cluster --cluster-name trip-planner

# Build and push images to ECR
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <account-id>.dkr.ecr.us-east-1.amazonaws.com

docker build -f Dockerfile.backend -t trip-planner-backend .
docker tag trip-planner-backend:latest <account-id>.dkr.ecr.us-east-1.amazonaws.com/trip-planner-backend:latest
docker push <account-id>.dkr.ecr.us-east-1.amazonaws.com/trip-planner-backend:latest

docker build -f Dockerfile.frontend -t trip-planner-frontend .
docker tag trip-planner-frontend:latest <account-id>.dkr.ecr.us-east-1.amazonaws.com/trip-planner-frontend:latest
docker push <account-id>.dkr.ecr.us-east-1.amazonaws.com/trip-planner-frontend:latest
```

#### Using Elastic Beanstalk

```bash
# Install EB CLI
pip install awsebcli

# Initialize and deploy
eb init trip-planner
eb create production
eb deploy
```

### Google Cloud Platform

#### Using Cloud Run

```bash
# Build and deploy backend
gcloud builds submit --tag gcr.io/PROJECT_ID/trip-planner-backend .
gcloud run deploy trip-planner-backend --image gcr.io/PROJECT_ID/trip-planner-backend --platform managed

# Build and deploy frontend
gcloud builds submit --tag gcr.io/PROJECT_ID/trip-planner-frontend .
gcloud run deploy trip-planner-frontend --image gcr.io/PROJECT_ID/trip-planner-frontend --platform managed
```

#### Using GKE

```bash
# Create cluster
gcloud container clusters create trip-planner --num-nodes=3

# Deploy using kubectl
kubectl apply -f k8s/
```

### Azure Deployment

#### Using Container Instances

```bash
# Create resource group
az group create --name trip-planner-rg --location eastus

# Deploy container group
az container create --resource-group trip-planner-rg --file docker-compose.yml
```

## Monitoring and Logging

### Health Checks

- Backend health: `http://your-domain/health`
- Frontend health: `http://your-domain:3000`

### Logging

```bash
# View application logs
docker-compose logs -f backend
docker-compose logs -f frontend

# Export logs
docker-compose logs --no-color backend > backend.log
```

### Monitoring with Prometheus (Optional)

Add monitoring stack:

```yaml
# Add to docker-compose.yml
prometheus:
  image: prom/prometheus
  ports:
    - "9090:9090"
  volumes:
    - ./prometheus.yml:/etc/prometheus/prometheus.yml

grafana:
  image: grafana/grafana
  ports:
    - "3001:3000"
  environment:
    - GF_SECURITY_ADMIN_PASSWORD=admin
```

## Backup and Recovery

### Database Backup

```bash
# PostgreSQL backup
docker-compose exec postgres pg_dump -U trip_user trip_planner > backup.sql

# SQLite backup
docker-compose exec backend cp /app/trip_planner.db /app/data/backup_$(date +%Y%m%d_%H%M%S).db
```

### Restore Database

```bash
# PostgreSQL restore
docker-compose exec -T postgres psql -U trip_user trip_planner < backup.sql

# SQLite restore
docker-compose exec backend cp /app/data/backup_file.db /app/trip_planner.db
```

## Scaling

### Horizontal Scaling

```bash
# Scale backend services
docker-compose up -d --scale backend=5

# Scale with load balancer
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d --scale backend=5 --scale frontend=3
```

### Vertical Scaling

Update resource limits in `docker-compose.prod.yml`:

```yaml
services:
  backend:
    deploy:
      resources:
        limits:
          cpus: '2.0'
          memory: 4G
```

## Troubleshooting

### Common Issues

1. **Port conflicts**: Ensure ports 3000, 8000, 5432, 6379 are available
2. **Memory issues**: Increase Docker memory allocation
3. **SSL certificate errors**: Verify certificate paths and permissions
4. **Database connection issues**: Check DATABASE_URL and network connectivity

### Debug Commands

```bash
# Check container status
docker-compose ps

# Inspect container
docker-compose exec backend bash

# Check logs
docker-compose logs --tail=100 backend

# Restart specific service
docker-compose restart backend
```

## Security Considerations

1. **Environment Variables**: Never commit API keys to version control
2. **SSL/TLS**: Always use HTTPS in production
3. **Database Security**: Use strong passwords and restrict access
4. **Network Security**: Configure firewalls and security groups
5. **Container Security**: Regularly update base images
6. **API Rate Limiting**: Configure appropriate rate limits in nginx

## Performance Optimization

1. **Caching**: Enable Redis caching for API responses
2. **CDN**: Use CloudFront, CloudFlare, or similar for static assets
3. **Database Optimization**: Use connection pooling and query optimization
4. **Container Resources**: Set appropriate CPU and memory limits
5. **Load Balancing**: Use multiple backend instances behind a load balancer

## Maintenance

### Regular Tasks

1. **Update Dependencies**: Regularly update Docker images and dependencies
2. **Monitor Logs**: Check for errors and performance issues
3. **Backup Data**: Implement automated backup procedures
4. **Security Updates**: Apply security patches promptly
5. **Performance Monitoring**: Monitor resource usage and response times

### Update Procedure

```bash
# Pull latest images
docker-compose pull

# Restart with new images
docker-compose up -d

# Clean up old images
docker image prune -f
```