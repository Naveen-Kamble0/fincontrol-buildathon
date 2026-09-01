# FinControl AI

FinControl AI is a financial control and reconciliation system designed to help finance teams monitor financial operations, identify exceptions, investigate issues, and maintain reliable audit records.

## Problem

Finance teams often need to monitor transactions, reconcile financial records, investigate exceptions, and track operational changes across different workflows.

FinControl AI brings these activities together in one system to provide better visibility, stronger controls, and a more structured way to identify and investigate financial issues.

## Key Features

- Financial transaction reconciliation
- Exception detection and management
- Exception investigation workflow
- Audit tracking
- Employee access and authorization controls
- Employee security and session management
- Hash-based audit record integrity
- Financial operations dashboard
- Reconciliation monitoring
- Secure authentication
- Database migration management
- Interactive and animated frontend experience

## Security and Audit Integrity

Security and audit integrity are important parts of FinControl AI.

The system includes authentication, authorization, employee security controls, session management, and audit tracking.

Hash-based integrity mechanisms are used for audit records to help detect unauthorized changes and maintain trust in the audit trail.

## System Architecture

FinControl AI consists of a backend responsible for financial and security operations and a frontend responsible for the user interface.

### Backend

The backend handles:

- Authentication and authorization
- Employee management
- Transaction processing
- Reconciliation
- Exception management
- Investigation workflows
- Audit logging
- Security controls
- Database access and migrations

### Frontend

The frontend provides:

- Financial operations dashboard
- Exception management interface
- Audit interface
- Employee management
- Reconciliation interface
- Secure login
- Interactive visualizations and animations

## Technology Stack

### Backend

- Python
- FastAPI
- SQLAlchemy
- Alembic
- PostgreSQL

### Frontend

- React
- Vite
- JavaScript
- CSS
- GSAP
- Lucide React

### Testing and Quality

- Pytest
- ESLint
- npm audit
- Production build validation

## Why Alembic?

Alembic is used to manage and version database schema changes.

This allows database changes to be tracked and applied in a controlled and reproducible way as the system evolves.

## Frontend Experience

GSAP is used for smooth animations and transitions in the FinControl interface.

These animations improve the overall user experience while keeping the financial and security logic separate from the presentation layer.

## Project Structure

```text
fincontrol-buildathon/
├── backend/
├── frontend/
├── alembic/
├── tests/
├── alembic.ini
├── requirements.txt
└── .gitignore
```


## Project Status

FinControl AI was built for the Razorpay AI Builder Buildathon under the **AI Finance Controller** track.

The current implementation focuses on financial controls, reconciliation, exception management, investigation workflows, audit integrity, employee security, and operational visibility.

The system is designed so that additional AI-driven capabilities and production integrations can be added as the platform evolves.

## Repository

This repository contains the source code for FinControl AI.

Built by **Naveen Kamble**.#
