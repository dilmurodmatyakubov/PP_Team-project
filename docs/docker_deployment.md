# Docker Deployment Guide

## Build the application

```bash
docker compose build
```

## Start the application

```bash
docker compose up -d
```

## Check application health

http://localhost:5000/health

## View container status

```bash
docker ps
```

## View application logs

```bash
docker logs group09-air-quality
```

## Stop the application

```bash
docker compose down
```