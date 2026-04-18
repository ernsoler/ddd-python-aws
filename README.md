# ddd-python-aws

A hands-on reference implementation of **Domain-Driven Design (DDD)** patterns on AWS Serverless, built by reading [*Architecture Patterns with Python*](https://www.cosmicpython.com/) (Cosmic Python) — no code generators, no AI assistance, just the book and the keyboard.

The project demonstrates how to apply DDD tactical patterns (aggregates, repositories, unit of work, domain events, message bus) in a real AWS environment using Python, DynamoDB, EventBridge, and Lambda — all wired together with a clean hexagonal architecture.

---

## Table of Contents

- [Architecture Overview](#architecture-overview)
- [Project Structure](#project-structure)
- [Domain Model](#domain-model)
- [DDD Patterns](#ddd-patterns)
- [AWS Infrastructure](#aws-infrastructure)
- [Getting Started](#getting-started)
- [Running Tests](#running-tests)
- [Deployment](#deployment)
- [Tech Stack](#tech-stack)

---

## Architecture Overview

The project follows a **hexagonal (ports and adapters) architecture** with vertical slicing by bounded context:

```
┌─────────────────────────────────────────────────┐
│  Entrypoints  (Lambda handlers — cron, events)  │
├─────────────────────────────────────────────────┤
│  Application Services  (commands, use cases)    │
├─────────────────────────────────────────────────┤
│  Domain Layer  (aggregates, events, rules)      │
├─────────────────────────────────────────────────┤
│  Adapters  (repository, unit of work, bus)      │
├─────────────────────────────────────────────────┤
│  Infrastructure  (DynamoDB, EventBridge)        │
└─────────────────────────────────────────────────┘
```

The domain layer has **zero AWS dependencies**. Infrastructure concerns are fully isolated behind protocol-based adapters, making every business rule independently testable.

---

## Project Structure

```
ddd-python-aws/
├── src/
│   ├── shared/                          # Cross-cutting DDD building blocks
│   │   ├── base_types.py               # ValueObject, Entity, Aggregate, DomainEvent, Command
│   │   ├── logging.py                  # Structured Lambda logger
│   │   └── adapters/
│   │       ├── unit_of_work.py         # UoW pattern + DynamoDB session management
│   │       ├── event_publisher.py      # EventBridge publisher (Protocol + implementation)
│   │       └── persistence/
│   │           ├── commons.py          # Repository, SessionDB, WriteOperation protocols
│   │           └── dynamodb_repository.py  # Generic DynamoDB repository
│   │
│   ├── company/                         # Company bounded context
│   │   ├── domain/
│   │   │   ├── aggregate.py            # Company aggregate root + CompanyId + CompanyStatus
│   │   │   └── events.py               # CompanyCreated domain event
│   │   ├── adapters/
│   │   │   └── repository.py           # Company repository factory
│   │   ├── service/
│   │   │   ├── company.py              # Application services (create, get)
│   │   │   ├── commands.py             # CreateCompany command
│   │   │   └── exceptions.py           # CompanyAlredyExistError
│   │   └── entrypoints/
│   │       ├── cron/handler_test.py    # Lambda: create / get company
│   │       └── events/company.py       # Lambda: EventBridge listener
│   │
│   └── employee/                        # Employee bounded context
│       └── domain/
│           ├── aggregate.py            # Employee aggregate root + EmployeeId + EmployeeStatus
│           └── events.py               # EmployeeCreated, EmployeeActivated, Disabled, Blocked
│
├── tests/
│   ├── conftest.py                      # moto-backed fixtures (DynamoDB + EventBridge)
│   ├── src/
│   │   ├── fake_shared_adapters.py      # FakeEventBridgePublisher for event assertions
│   │   ├── company/
│   │   │   ├── domain/test_company_aggregate.py
│   │   │   └── service/test_company.py
│   │   ├── employee/domain/test_employee_aggregate.py
│   │   └── shared/adapters/
│   │       ├── test_repository.py
│   │       ├── test_uow.py
│   │       └── test_event_publisher.py
│   └── shared/test_base_types.py
│
├── Dockerfile                           # Python 3.12-slim + Node 20 LTS dev image
├── Makefile                             # Common dev and deploy commands
├── requirements.txt                     # Production dependencies
├── requirements-dev.txt                 # Dev/test dependencies (includes moto)
└── serverless.yml                       # IaC — Lambda, DynamoDB, EventBridge
```

---

## Domain Model

### Company (bounded context — fully implemented)

```
Company (DomainAggregate)
├── id: CompanyId          # Natural key: company name
├── name: str
├── address: str
├── status: CompanyStatus  # ENABLED | DISABLED
└── country: Country       # USA | ARG | DOM | CO

Events
└── CompanyCreated         # emitted on Company.create()
```

### Employee (bounded context — domain layer complete)

```
Employee (DomainAggregate)
├── id: EmployeeId         # Composite key: name#email
├── company_id: str        # Reference to Company (cross-context FK)
└── status: EmployeeStatus # ACTIVE | INACTIVE | BLOCKED

Events
├── EmployeeCreated        # emitted on Employee.create()
├── EmployeeActivated      # emitted on Employee.active()
├── EmployeeDisabled       # emitted on Employee.inactive()
└── EmployeeBlocked        # emitted on Employee.block()
```

### Shared Building Blocks (`src/shared/base_types.py`)

| Class | Description |
|---|---|
| `ValueObject` | Immutable Pydantic model (`frozen=True`) |
| `EntityId` / `Key` | Composite key builder (`name#email` style) |
| `EpochTime` | Nanosecond-precision timestamp |
| `Entity` | Base entity with typed `EntityId` |
| `RootEntity` | Adds `version`, `created`, `last_update` |
| `DomainAggregate` | Aggregate root — accumulates and drains domain events |
| `DomainEvent` | Base event with UUID, timestamp, and `domain_name` |
| `Command` | Immutable command value object |
| `Country` | Enum: USA, ARG, DOM, CO |

---

## DDD Patterns

### Repository

A generic `DynamoDbRepository[E]` implements the `Repository[E]` protocol:

- `put(item)` — conditional write (`attribute_not_exists`) prevents overwrites
- `update(item)` — expression-based update with `ExpressionAttributeNames` for reserved-word safety
- `get_by_id(id)` — raises `ValueError` if not found
- `find_by_id(id)` — safe Optional wrapper
- `get_all()` — lazy paginated scan (Iterator)

Each write increments `version` on a copy before persisting — the foundation for optimistic locking.

### Unit of Work

`DynamoDbUnitOfWork` coordinates writes and event publishing within a single atomic boundary:

```python
with uow.transaction():
    company_repository.put(company)
    uow.publish_events(company.pull_events())
# On context exit:
# 1. DynamoDB transact_write_items (atomic, up to 100 ops)
# 2. EventBridge put_events for all collected domain events
```

Two transaction modes:
- `transaction()` — single DynamoDB atomic transaction (≤ 100 items)
- `batch()` — chunked transactions for larger write sets

### Domain Events

Aggregates accumulate events internally and expose them via `pull_events()` (drains the list). The UoW publishes them to EventBridge after a successful DB commit:

```python
company = Company.create(name="Acme", ...)
# company._events = [CompanyCreated(...)]

with uow.transaction():
    repo.put(company)
    uow.publish_events(company.pull_events())
# → DynamoDB write + EventBridge publish, atomically committed
```

### Command Pattern

Commands are immutable value objects that carry intent to the application service:

```python
class CreateCompany(Command):
    name: str
    address: str
    country: Country

service.create_new_company(uow=uow, input=CreateCompany(...))
```

---

## AWS Infrastructure

All infrastructure is defined in `serverless.yml`.

### Resources

| Resource | Type | Purpose |
|---|---|---|
| `AggregateCompany` | DynamoDB Table | Company aggregate store (PAY_PER_REQUEST, DynamoDB Streams enabled) |
| `CompanyEventBus` | EventBridge Bus | Domain event routing |

### Lambda Functions

| Function | Trigger | Timeout | Description |
|---|---|---|---|
| `CreateCompanyTest` | Manual / cron | 10s | Creates a Company aggregate |
| `GetCompanyByIdTest` | Manual / cron | 5s | Retrieves Company by ID |
| `CompanyEventsListener` | EventBridge (`source: Company`) | 15s | Processes company domain events |

### IAM (Least Privilege)

The Lambda execution role is scoped to specific resource ARNs:

```yaml
DynamoDB:  PutItem, UpdateItem, GetItem, Query, ConditionCheckItem, TransactWriteItems
           → only the AggregateCompany table ARN

EventBridge: PutEvents
             → only the CompanyEventBus ARN
```

---

## Getting Started

### Prerequisites

- Docker (recommended — use the devcontainer)
- Or: Python 3.12, Node.js 20, AWS CLI

### With Dev Container (recommended)

Open the repo in VS Code and select **Reopen in Container**. The container runs Python 3.12 + Node 20, and installs all dev dependencies automatically via `postCreateCommand`.

Set your AWS credentials in `.devcontainer/config.env` (copy from the placeholder):

```env
AWS_ACCESS_KEY_ID=your-key
AWS_SECRET_ACCESS_KEY=your-secret
AWS_DEFAULT_REGION=us-east-1
```

### Local Setup (without Docker)

```bash
# Create a Python 3.12 virtual environment
python3.12 -m venv .venv
source .venv/bin/activate

# Install all dev dependencies
make install-dev
```

---

## Running Tests

Tests use **moto** to spin up real AWS services (DynamoDB + EventBridge) in-process — no mocking, no hand-rolled fakes, full fidelity with the IaC table schema.

```bash
# Full suite
make test

# Only @pytest.mark.unittest tests
make test-unit
```

### Test Structure

| Layer | Test File | Coverage |
|---|---|---|
| Domain — Company | `test_company_aggregate.py` | create, enable, disable, events, pull_events drain |
| Domain — Employee | `test_employee_aggregate.py` | create, active, inactive, block, state transitions, events |
| Service layer | `test_company.py` | create, get, duplicate detection, event publishing |
| Repository | `test_repository.py` | put, update, get, find, get_all, duplicate error |
| Unit of Work | `test_uow.py` | transaction, batch, commit, publish_events, error paths |
| Event publisher | `test_event_publisher.py` | publish, empty list, event format |
| Base types | `test_base_types.py` | ValueObject, Entity, split_list, EpochTime |

The `conftest.py` fixture creates the DynamoDB table and EventBridge bus with the **exact same schema as `serverless.yml`** before each test, ensuring test behaviour matches production deployment.

---

## Deployment

```bash
# Deploy to dev (default)
make deploy

# Deploy to a specific stage/region
make deploy STAGE=staging REGION=eu-west-1

# Deploy to production (5-second abort window)
make deploy-prod

# Tear down a stack
make remove STAGE=dev

# Tail function logs
make logs FUNCTION=CreateCompanyTest STAGE=dev
```

---

## Tech Stack

| Category | Technology |
|---|---|
| Language | Python 3.12 |
| Domain / validation | Pydantic v2, pydantic-settings v2 |
| Persistence | AWS DynamoDB (PAY_PER_REQUEST, atomic transactions) |
| Messaging | AWS EventBridge |
| Compute | AWS Lambda (ARM64, Python 3.12 runtime) |
| IaC | Serverless Framework v3 |
| Testing | pytest, moto (DynamoDB + EventBridge), pytest-mock |
| Resilience | backoff (Fibonacci retry on transient failures) |
| Dev tooling | black, mypy, make |
| Dev environment | Docker devcontainer (Python 3.12-slim + Node 20) |

---

## Reference

- [Architecture Patterns with Python](https://www.cosmicpython.com/) — Harry Percival & Bob Gregory
- [AWS DynamoDB Transactions](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/transaction-apis.html)
- [AWS EventBridge](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-what-is.html)
- [moto — AWS mock library](https://docs.getmoto.org/)
- [Serverless Framework](https://www.serverless.com/framework/docs)
