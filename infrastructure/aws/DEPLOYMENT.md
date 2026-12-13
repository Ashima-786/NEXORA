# NEXORA AWS Production Deployment Blueprint

## Recommended AWS Topology
- **Compute**: Amazon ECS (Fargate) running two services (`nexora-backend` Uvicorn + `nexora-celery-worker`) behind an Application Load Balancer (ALB) with WebSocket stickiness enabled.
- **Frontend**: S3 + Amazon CloudFront (or ECS Nginx container) routing `/api/*` and `/ws` to the ALB.
- **Database**: Amazon RDS for PostgreSQL 16 with `pgvector` extension enabled (`CREATE EXTENSION IF NOT EXISTS vector;`) inside private subnets.
- **Cache & Broker**: Amazon ElastiCache for Redis (Valkey/Redis 7) for Celery task queues and multi-replica WebSocket pub/sub.
- **Secrets**: AWS Secrets Manager injecting `SECRET_KEY`, `CREDENTIALS_ENCRYPTION_KEY`, `DATABASE_URL`, and `REDIS_URL` into ECS task definitions.
- **Object Storage**: Amazon S3 bucket (`S3_BUCKET_NAME`) for archival document backups and generated Creation Studio artifacts.
