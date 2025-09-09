# AI Mentor Buddy - Deployment Guide

This guide covers deploying the AI Mentor Buddy CTA integration to production environments.

## Overview

The AI Mentor Buddy consists of:
- **Backend API**: FastAPI-based service handling AI interactions, document processing, and user management
- **Frontend Widget**: React-based CTA widget that can be embedded in mentor-mentee platforms
- **Database**: PostgreSQL for data persistence
- **Cache**: Redis for session management and caching
- **Storage**: MinIO/S3 for document storage
- **Vector DB**: Pinecone or ChromaDB for document embeddings

## Prerequisites

- Docker and Docker Compose
- Kubernetes cluster (for production)
- Domain name and SSL certificates
- AI service API keys (OpenAI, Anthropic, etc.)
- Cloud storage credentials (AWS S3 or MinIO)
- Vector database setup (Pinecone account or self-hosted ChromaDB)

## Environment Configuration

### Required Environment Variables

```bash
# Application
ENVIRONMENT=production
SECRET_KEY=your-super-secure-secret-key
API_HOST=0.0.0.0
API_PORT=8000

# Database
DATABASE_URL=postgresql://user:password@postgres:5432/ai_mentor_buddy
REDIS_URL=redis://redis:6379/0

# Storage
MINIO_ENDPOINT=your-minio-endpoint.com
MINIO_ACCESS_KEY=your_access_key
MINIO_SECRET_KEY=your_secret_key
MINIO_BUCKET_NAME=ai-mentor-docs
MINIO_USE_SSL=true

# AI Services
OPENAI_API_KEY=your_openai_api_key
ANTHROPIC_API_KEY=your_anthropic_api_key
PINECONE_API_KEY=your_pinecone_api_key
PINECONE_ENVIRONMENT=your_pinecone_env
PINECONE_INDEX_NAME=ai-mentor-documents

# Integration
PLATFORM_API_URL=https://your-mentor-platform.com/api
PLATFORM_API_KEY=your_platform_api_key

# Monitoring
SENTRY_DSN=your_sentry_dsn
LOG_LEVEL=INFO
```

## Docker Compose Deployment

### 1. Production Docker Compose

Create `docker-compose.prod.yml`:

```yaml
version: '3.8'

services:
  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_DB: ai_mentor_buddy
      POSTGRES_USER: ${DB_USER}
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./scripts/init-db.sql:/docker-entrypoint-initdb.d/init-db.sql
    restart: unless-stopped
    networks:
      - ai-mentor-network

  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data
    restart: unless-stopped
    networks:
      - ai-mentor-network

  backend:
    build: 
      context: ./backend
      dockerfile: Dockerfile
    environment:
      - ENVIRONMENT=production
      - DATABASE_URL=postgresql://${DB_USER}:${DB_PASSWORD}@postgres:5432/ai_mentor_buddy
      - REDIS_URL=redis://redis:6379
    depends_on:
      - postgres
      - redis
    restart: unless-stopped
    networks:
      - ai-mentor-network

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    depends_on:
      - backend
    restart: unless-stopped
    networks:
      - ai-mentor-network

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/prod.conf:/etc/nginx/nginx.conf
      - ./ssl:/etc/ssl
    depends_on:
      - backend
      - frontend
    restart: unless-stopped
    networks:
      - ai-mentor-network

volumes:
  postgres_data:
  redis_data:

networks:
  ai-mentor-network:
    driver: bridge
```

### 2. Deploy with Docker Compose

```bash
# Clone repository
git clone <repository-url>
cd ai-mentor-buddy

# Set up environment
cp .env.example .env
# Edit .env with production values

# Deploy
docker-compose -f docker-compose.prod.yml up -d

# Check logs
docker-compose logs -f
```

## Kubernetes Deployment

### 1. Create Namespace

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: ai-mentor-buddy
```

### 2. ConfigMap and Secrets

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: ai-buddy-config
  namespace: ai-mentor-buddy
data:
  API_HOST: "0.0.0.0"
  API_PORT: "8000"
  ENVIRONMENT: "production"
  LOG_LEVEL: "INFO"

---
apiVersion: v1
kind: Secret
metadata:
  name: ai-buddy-secrets
  namespace: ai-mentor-buddy
type: Opaque
stringData:
  SECRET_KEY: "your-super-secure-secret-key"
  DATABASE_URL: "postgresql://user:password@postgres:5432/ai_mentor_buddy"
  OPENAI_API_KEY: "your_openai_api_key"
  SENTRY_DSN: "your_sentry_dsn"
```

### 3. Database Deployment

```yaml
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: postgres
  namespace: ai-mentor-buddy
spec:
  serviceName: postgres
  replicas: 1
  selector:
    matchLabels:
      app: postgres
  template:
    metadata:
      labels:
        app: postgres
    spec:
      containers:
      - name: postgres
        image: postgres:15-alpine
        env:
        - name: POSTGRES_DB
          value: ai_mentor_buddy
        - name: POSTGRES_USER
          value: postgres
        - name: POSTGRES_PASSWORD
          valueFrom:
            secretKeyRef:
              name: postgres-secret
              key: password
        volumeMounts:
        - name: postgres-data
          mountPath: /var/lib/postgresql/data
  volumeClaimTemplates:
  - metadata:
      name: postgres-data
    spec:
      accessModes: [ "ReadWriteOnce" ]
      resources:
        requests:
          storage: 10Gi
```

### 4. Backend Deployment

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ai-buddy-backend
  namespace: ai-mentor-buddy
spec:
  replicas: 3
  selector:
    matchLabels:
      app: ai-buddy-backend
  template:
    metadata:
      labels:
        app: ai-buddy-backend
    spec:
      containers:
      - name: backend
        image: your-registry/ai-mentor-buddy-backend:latest
        envFrom:
        - configMapRef:
            name: ai-buddy-config
        - secretRef:
            name: ai-buddy-secrets
        ports:
        - containerPort: 8000
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
        resources:
          requests:
            memory: "256Mi"
            cpu: "250m"
          limits:
            memory: "512Mi"
            cpu: "500m"
```

## Embedding the Widget

### Integration in External Platform

To embed the AI Buddy widget in your mentor-mentee platform:

```html
<!DOCTYPE html>
<html>
<head>
    <title>Your Mentor Platform</title>
    <!-- Your existing head content -->
</head>
<body>
    <!-- Your existing platform content -->
    
    <!-- AI Mentor Buddy Widget -->
    <div id="ai-mentor-buddy-widget"></div>
    
    <!-- Load the widget -->
    <script src="https://your-ai-buddy-domain.com/widget.js"></script>
    <script>
        // Initialize the AI Buddy widget
        window.AIMentorBuddy.init({
            containerId: 'ai-mentor-buddy-widget',
            config: {
                title: 'AI Mentor Assistant',
                theme: {
                    primary_color: '#your-brand-color',
                    font_family: 'Your-Font-Family'
                }
            },
            userContext: {
                userId: 'current-user-id',
                role: 'mentee', // or 'mentor', 'admin'
                orgId: 'your-org-id',
                name: 'User Name',
                email: 'user@example.com'
            },
            onInteraction: function(eventType, data) {
                // Handle widget interactions
                console.log('AI Buddy interaction:', eventType, data);
                
                // Send analytics to your platform
                yourAnalytics.track(eventType, data);
            }
        });
    </script>
</body>
</html>
```

### React Integration

```tsx
import React from 'react';
import { AIMentorBuddyWidget } from '@ai-mentor-buddy/react-widget';

function YourPlatformComponent() {
  const userContext = {
    userId: getCurrentUserId(),
    role: getUserRole(),
    orgId: getOrganizationId(),
    name: getUserName(),
    email: getUserEmail(),
  };

  return (
    <div>
      {/* Your platform content */}
      
      <AIMentorBuddyWidget 
        config={{
          title: 'AI Mentor Assistant',
          theme: {
            primary_color: '#your-brand-color'
          }
        }}
        userContext={userContext}
        onInteraction={(eventType, data) => {
          // Handle interactions
          analytics.track(eventType, data);
        }}
      />
    </div>
  );
}
```

## Monitoring and Logging

### 1. Health Checks

The API provides health check endpoints:
- `GET /health` - Basic health status
- `GET /health/detailed` - Detailed system status

### 2. Metrics Collection

Use Prometheus for metrics collection:

```yaml
# prometheus.yml
scrape_configs:
  - job_name: 'ai-mentor-buddy'
    static_configs:
      - targets: ['ai-buddy-backend:8000']
    metrics_path: '/metrics'
```

### 3. Log Aggregation

Configure log shipping to your preferred service:
- ELK Stack (Elasticsearch, Logstash, Kibana)
- Grafana Loki
- AWS CloudWatch
- Google Cloud Logging

## Security Considerations

### 1. Network Security

- Use HTTPS only in production
- Configure proper CORS policies
- Implement rate limiting
- Use VPC/private networks where possible

### 2. Data Protection

- Encrypt data at rest and in transit
- Implement proper access controls
- Regular security audits
- GDPR/privacy compliance

### 3. API Security

- JWT token authentication
- API rate limiting
- Input validation and sanitization
- SQL injection prevention

## Scaling Considerations

### 1. Horizontal Scaling

- Backend API: Scale pods based on CPU/memory usage
- Database: Consider read replicas for high load
- Redis: Use Redis Cluster for high availability

### 2. Performance Optimization

- CDN for static assets
- Database query optimization
- Caching strategies
- Connection pooling

## Backup and Recovery

### 1. Database Backups

```bash
# Automated daily backups
kubectl create cronjob postgres-backup \
  --image=postgres:15-alpine \
  --schedule="0 2 * * *" \
  -- pg_dump -h postgres -U postgres ai_mentor_buddy > /backups/$(date +%Y%m%d).sql
```

### 2. Application State

- Regular snapshots of vector databases
- Configuration backups
- Document storage backups

## Troubleshooting

### Common Issues

1. **Database Connection Issues**
   - Check connection strings
   - Verify network connectivity
   - Check database logs

2. **AI Service Errors**
   - Verify API keys
   - Check rate limits
   - Monitor service status

3. **Widget Not Loading**
   - Check CORS configuration
   - Verify script loading
   - Check browser console for errors

### Debug Commands

```bash
# Check pod status
kubectl get pods -n ai-mentor-buddy

# View logs
kubectl logs -f deployment/ai-buddy-backend -n ai-mentor-buddy

# Connect to database
kubectl exec -it postgres-0 -n ai-mentor-buddy -- psql -U postgres ai_mentor_buddy

# Test API health
curl https://your-domain.com/health
```

## Support and Maintenance

- Regular updates for security patches
- Monitor AI service API changes
- Performance monitoring and optimization
- User feedback integration
- Feature updates and enhancements
