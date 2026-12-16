# DAAV - Data Alignment, Aggregation and Vectorisation Platform

DAAV is an open-source platform for Data Alignment, Aggregation and Vectorisation built with modern web technologies. It provides a comprehensive solution for data processing, alignment, aggregation, vectorisation, and visualization through a web-based interface with visual workflow capabilities.

## 🎯 What is DAAV?

DAAV enables you to:
- **Design visual workflows**: Create data processing pipelines with an intuitive graphical interface
- **Process multiple formats**: Native support for CSV, Parquet, Excel, JSON and more
- **Analyze in real-time**: Interactive data exploration with integrated tools
- **Connect multiple sources**: REST APIs, databases, local files
- **Visualize results**: Integrated charts and tables for analysis

## 🏗️ Technical Architecture

- **Frontend**: Angular 19 with Ionic 8 components and Rete.js 2 for workflow design
- **Backend**: High-performance FastAPI with async support (served by Gunicorn + Uvicorn workers in Docker)
- **Database**: MongoDB 7.0 (via Beanie ODM) for scalable storage
- **Authentication**: JWT (access/refresh tokens), Argon2 password hashing, admin/user roles
- **Workflow Engine**: Custom engine for data pipeline execution

## 🚀 Quick Installation

### Option 1: Docker (Recommended)
```bash
git clone https://github.com/Prometheus-X-association/daav.git
cd daav
# Required Docker secrets: password of the "admin" account created on first start, and MongoDB password
mkdir -p secrets
python3 -c "import secrets; print(secrets.token_urlsafe(16) + '-Aa1')" > secrets/admin_firstlaunch
python3 -c "import secrets; print(secrets.token_urlsafe(24))" > secrets/mongo_root_password
docker-compose up -d
```

Log in with the user `admin` and the content of `secrets/admin_firstlaunch`; a password change is required at first login.
`./docker-start.sh` creates these files automatically when they are missing.

**Access**:
- **Application**: http://localhost:8080
- **API Documentation**: http://localhost:8081/docs
- **MongoDB Admin** (optional): http://localhost:8083

#### Docker Services
| Service | Port | Description |
|---------|------|-------------|
| Frontend | 8080 | Angular/Nginx user interface |
| Backend | 8081 | FastAPI REST API |
| MongoDB | — | Database (internal Docker network only, port not published) |
| Mongo Express | 8083 | Database admin (optional, `admin` profile) |
| Elasticsearch | 9200 | Test node (optional, `elastic` profile, published on 127.0.0.1 only) |

> ⚠️ The MongoDB password is the `secrets/mongo_root_password` Docker secret (user `admin`, also the Mongo Express login). It is only applied when the database volume is created: databases created before this secret still use `admin123` until it is changed (see [Changing the MongoDB password](DOCKER_DEPLOYMENT.md#changing-the-mongodb-password)).
> `JWT_SECRET_KEY` and `FIELD_ENCRYPTION_KEY` have no default value: on first start, temporary keys are generated and an error is logged until you copy them to your configuration and save them in a secrets vault (see [Application secrets](docs/SECURITY.md#application-secrets)).

#### Useful Docker Commands
```bash
# Start with MongoDB admin interface
docker-compose --profile admin up -d

# Start an Elasticsearch test node and load the sample indices (see docs/ELASTICSEARCH.md)
# (requires ELASTIC_PASSWORD, and ALLOWED_PRIVATE_HOSTS=elasticsearch in backendApi/.env)
ELASTIC_PASSWORD=<password> docker-compose --profile elastic up -d
ES_PASSWORD=<password> docs/test-files/elasticsearch/seed.sh

# View logs
docker-compose logs -f

# Stop services
docker-compose down

# Rebuild and restart
docker-compose up -d --build
```

> 🔧 **For advanced configuration and troubleshooting**: [Docker Deployment Guide](DOCKER_DEPLOYMENT.md)

### Option 2: Local Installation

**Prerequisites**: Node.js `^20.19.0 || ^22.12.0 || >=24.0.0` (Angular 21), Python 3.11 to 3.13 (not 3.14: Beanie does not support it yet; the Docker image uses 3.13), a running MongoDB instance (required: users, datasets and workflows are stored in it)

#### Frontend (Angular + Ionic)
```bash
cd frontendApp
npm install
npm start  # http://localhost:4200
```

#### Backend (FastAPI)
```bash
cd backendApi
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env  # Configure your variables
uvicorn app.main:app --reload --port 8000
```

On first launch (when no user exists) the backend creates an admin user named `admin`, whose password is read
from the file set by `ADMIN_PASSWORD_FILE` (default: `/run/secrets/admin_firstlaunch`, the Docker secret).
Outside Docker, create the file and point to it in `.env`:
```bash
mkdir -p secrets && python3 -c "import secrets; print(secrets.token_urlsafe(16) + '-Aa1')" > secrets/admin_firstlaunch
echo "ADMIN_PASSWORD_FILE=secrets/admin_firstlaunch" >> .env
```
If the file is missing or the password does not meet the password policy, no admin is created and an error is logged.
A password change is required at first login: until it is done, the API only allows
`GET /auth/me` and `POST /auth/change-password`, and the frontend redirects to the change password page.

**API Documentation**: http://localhost:8000/docs

## 📊 Key Features

- **Workflow Designer**: Visual interface for creating workflows with Rete.js
- **Data Processing**: Support for CSV, Parquet, Excel, JSON
- **Interactive Analysis**: Real-time data exploration
- **Complete REST API**: Automatic documentation with Swagger
- **Multiple Connectors**: Databases, external APIs, files
- **Integrated Visualizations**: Dynamic charts and tables

## 📁 Project Structure

```
daav/
├── frontendApp/              # Angular frontend application
│   ├── src/app/             # Application source code
│   └── package.json         # Node.js dependencies
├── backendApi/              # FastAPI backend application
│   ├── app/                 # Application source code
│   │   ├── main.py         # FastAPI entry point
│   │   ├── config/         # Settings, database, logging, security config
│   │   ├── core/           # Main workflow engine
│   │   ├── enums/          # Node status, connection types, user roles
│   │   ├── middleware/     # Authentication & security middleware
│   │   ├── models/         # Pydantic / Beanie models
│   │   ├── nodes/          # Input, transform and output nodes
│   │   ├── routes/         # API endpoints
│   │   ├── services/       # Business logic
│   │   └── utils/          # Helpers (security, encryption, auth...)
│   ├── tests/               # Internal unit tests (pytest)
│   ├── component_tests/     # Component-level tests (HTTP API of a running instance)
│   ├── requirements.txt     # Python dependencies
│   └── .env.example        # Environment variables template
├── docker-compose.yml       # Docker configuration
├── docker-start.sh          # Interactive Docker Compose helper
└── docs/                    # Documentation
```

## ⚙️ Configuration

Configuration is done via environment variables. Copy `.env.example` to `.env` in the `backendApi/` folder. Main variables:

```bash
# MongoDB Configuration
MONGODB_URL=mongodb://localhost:27017
DATABASE_NAME=daav_datasets

# Server Configuration
HOST=0.0.0.0
PORT=8000
CORS_ORIGINS=http://localhost:4200,http://localhost:8080

# Secrets — no default value. If empty, temporary keys are generated in backendApi/secrets/
# and an error is logged until they are copied here (keep a copy in a secrets vault)
JWT_SECRET_KEY=           # min. 32 characters
FIELD_ENCRYPTION_KEY=     # Fernet key encrypting the dataset credentials
ALLOW_PUBLIC_REGISTRATION=false

# File Upload
MAX_FILE_SIZE=100MB
UPLOAD_DIR=uploads

# Logging
LOG_LEVEL=INFO
```

See [`backendApi/.env.example`](backendApi/.env.example) for the full list (SMTP for password reset, security middleware, security logs, domain whitelist...) and [docs/SECURITY.md](docs/SECURITY.md) for the security-related settings.

## 🧪 Testing

DAAV is tested at two levels:
- **Internal unit tests**: backend (pytest) and frontend (Jasmine + Karma) tests of the code itself. They need no running service: the backend tests use an in-memory MongoDB (mongomock) and mock the external services.
- **Component-level tests**: DAAV is tested as a black box, through its HTTP API, while it runs (Docker stack or local installation).

### Internal unit testing

#### Setup test environment

**Prerequisites**: Python 3.11 to 3.13 (not 3.14: Beanie does not support it yet), Node.js `^20.19.0 || ^22.12.0 || >=24.0.0` (Angular 21), and Chrome or Chromium for the frontend tests.

Backend:
```bash
cd backendApi
python3.13 -m venv .venv          # or: uv venv -p 3.13 .venv
source .venv/bin/activate         # Windows: .venv\Scripts\activate
pip install -r requirements.txt   # includes pytest, pytest-asyncio, pytest-cov and mongomock
```

Frontend:
```bash
cd frontendApp
npm install
```
If Chrome is not found, set `CHROME_BIN` (e.g. `export CHROME_BIN=/usr/bin/chromium`).

#### Run tests

Backend (from `backendApi`, with the virtual environment activated):
```bash
pytest                                  # all the unit tests (tests/)
pytest --cov=app --cov-report=term      # with coverage (--cov-report=html for an HTML report in htmlcov/)
pytest tests/security                   # one folder: core, models, nodes, routes, security, services, utils
pytest tests/services/test_workflow_service.py -v   # one file
```

**Elasticsearch integration tests** (`tests/integration`) run against a real node and are skipped unless `ES_TEST_URL` is set:
```bash
ES_TEST_URL=http://localhost:9200 ES_TEST_USER=elastic ES_TEST_PASSWORD=<password> pytest tests/integration
```

Frontend (from `frontendApp`):
```bash
npm test -- --watch=false                   # single run, headless Chrome
npm test -- --watch=false --code-coverage   # with coverage (report in coverage/)
npm test                                    # watch mode
```

#### Expected results

Test execution report, 2026-12-14, DAAV 2.0.0 (backend Python 3.13 / pytest 9.0.3, frontend Angular 21 / Karma + Jasmine, Chrome headless, Linux):

| Suite | Tests | Passed | Failed | Skipped | Coverage |
|---|---|---|---|---|---|
| Backend (`pytest`) | 1551 | 1537 | 0 | 14 | 85% of the statements of `app/` |
| Frontend (`npm test -- --watch=false`) | 421 | 421 | 0 | 0 | 66.9% lines, 67.0% statements, 66.2% functions, 55.4% branches |

The backend run ends with:
```
1537 passed, 14 skipped
```
and the frontend run with:
```
Executed 421 of 421 SUCCESS
```

Backend results per folder:

| Folder | Passed | Skipped |
|---|---|---|
| `tests/core` | 15 | 0 |
| `tests/models` | 19 | 0 |
| `tests/nodes` | 505 | 0 |
| `tests/routes` | 168 | 10 |
| `tests/security` | 190 | 0 |
| `tests/services` | 456 | 0 |
| `tests/utils` | 172 | 0 |
| `tests/test_lifespan.py` | 12 | 0 |
| `tests/integration` | 0 | 4 |

The 14 skipped tests are expected: the 4 Elasticsearch integration tests (no `ES_TEST_URL`), and 10 parametrized cases of `tests/routes/test_workflow_output_routes.py` that do not apply to one of the four output routes.
The tests print deprecation warnings of third-party libraries; they do not affect the result.

#### Test content

The backend test suite covers all the critical functionality:

**🔒 Security tests**
- **`test_path_security.py`**: Path traversal protection, dangerous pattern detection, Unix/Windows path attack prevention, null byte injection protection
- **`test_security_middleware.py`**: Rate limiting enforcement, request validation, suspicious pattern detection (and false positives), IP blocking, proxy header spoofing
- **`test_injection_validators.py`**: SQL identifier validation (MySQL), Elasticsearch index wildcard rejection, SSRF protection on API/Elastic URLs
- **`test_ssrf.py`**: SSRF checks with DNS resolution (hostnames resolving to internal addresses), `ALLOWED_PRIVATE_HOSTS` allowlist
- **`test_secret_keys.py`**: Temporary secret generation (persistence, file permissions, concurrent workers), refusal of public placeholder secrets, error logging

**🗃️ Model tests**
- **`test_dataset_interface.py`**: Encryption of sensitive dataset fields before persistence and plaintext restoration after write

**🔧 Service tests**
- **`test_user_service.py`**: User CRUD operations, permission management, resource ownership, password changes, duplicate username/email validation, admin enforcement, dataset/workflow sharing
- **`test_auth_service.py`**: User authentication, JWT token management (access/refresh), password reset flow, admin verification, inactive account handling
- **`test_workflow_service.py`**: Workflow CRUD operations, workflow validation, timestamp management, ownership checks, database error handling
- **`test_dataset_service.py`**: Dataset operations (File, MySQL, PTX), PDC chain context management, file format support (CSV, JSON, Parquet), pagination, user isolation
- **`test_pdc_service.py`**: PDC API integration, contract/ecosystem/participant fetching, service offering management, HTTP error handling, timeout/connection errors
- **`test_email_service.py`**: Email sending (plain text/HTML), password reset emails, SMTP configuration, authentication errors, multipart message structure
- **`test_reencryption_service.py`**: Re-encryption of stored dataset credentials (plain text, previous keys, temporary key), undecryptable values
- **`test_elastic_service.py`**: Elasticsearch client options and authentication modes, error translation, query parsing, paginated and point-in-time reads, bulk indexing, mapping inference
- **`test_migration_service.py`**: Config migration from INI files, dataset/workflow migration, validation errors, backup creation, mixed results handling

**🌐 Route tests** (`tests/routes`)
- Authentication, datasets (upload, content, errors), Elasticsearch and MySQL dashboards, PTX routes, workflow output routes (access control, filters) and OpenAPI schema generation, with the services mocked

**🔌 Node tests**
- **`test_elastic_nodes.py`**: Elasticsearch input (query, fields, maximum, sample) and output (fail / replace / append, id field, rejected documents) nodes

**🔄 Node transform tests**
- **`test_filter_transform.py`**: DataFrame filtering with AND/OR conditions, rule validation, Parquet support
- **`test_merge_transform.py`**: DataFrame merging from multiple sources, column mapping, Parquet file merging, data alignment
- **`test_flatten_transform.py`**: JSON flattening (nested objects and arrays), hierarchical data transformation, column naming conventions

**⚙️ Core tests**
- **`test_workflow.py`**: Workflow execution engine, node execution order, workflow validation
- **`test_execution_context.py`**: Execution context isolation, user/workflow context management, async context propagation, context cleanup
- **`test_node.py`**: Base node execution, input/output handling, error states, validation

**🛠️ Utility tests**
- **`test_utils.py`**: File size conversion, folder operations, pandas schema generation, data slicing, base64 decoding, file type detection, DataFrame filtering with DuckDB, route access verification
- **`test_drupal_filter_converter.py`**: Drupal JSON:API filter conversion to parameterized DuckDB queries (IN / NOT IN, identifier quoting against SQL injection)

The frontend has 86 spec files covering:
- **Workflow editor**: `core/workflow-editor`, `core/workflow-node-editor`, `nodes/node-block`
- **Nodes**: every input, transform and output node (`nodes/inputs`, `nodes/transforms`, `nodes/outputs`)
- **Components**: node rendering, sockets, connections, widgets, data mapper/filter, modals, dashboards, user profile
- **Models & services**: dataset models (API, MongoDB, MySQL, Elasticsearch, PTX), dataset/workflow/loading/Elasticsearch services

### Component-level testing

The component-level tests (`backendApi/component_tests`) call the HTTP API of a running DAAV backend: nothing of the application is imported or mocked, the data goes through the real MongoDB and file storage.
They automate the test cases of the [design document](docs/design-document.md#testing-independent-features):

| Test case | What is checked |
|---|---|
| TC0 Backend health | `GET /health` answers `healthy` |
| TC1 API documentation | `/docs` (Swagger UI) is served and `/openapi.json` lists the main routes |
| TC2 Authentication | a wrong password and a missing or invalid token are refused (401), a logged-in user gets its profile, the refresh token gives a new access token |
| TC3 Dataset creation | a CSV file is uploaded and declared as a dataset, which is then listed; a forbidden file type is refused (400) |
| TC4 Dataset content | the content of the dataset is returned |
| TC6 Workflow creation | a workflow (file input → API output) is stored and listed |
| TC7 Workflow execution | the workflow runs, both nodes end valid, the result is published on `/api/<url>`, filtered by the query string, and refused without the node token (403) |
| Isolation and deletion | another user sees neither the dataset nor the workflow and cannot run it; deleted datasets and workflows are gone |

TC5 (connecting two nodes in the visual editor) is a user interface action: it is covered by the frontend tests and the manual scenarios of the design document.
The admin account creates two temporary users that run the scenarios; the users and their datasets and workflows are deleted at the end.

#### Setup test environment

1. Start DAAV with Docker, as in [Quick Installation](#option-1-docker-recommended):
   ```bash
   mkdir -p secrets
   python3 -c "import secrets; print(secrets.token_urlsafe(16) + '-Aa1')" > secrets/admin_firstlaunch
   python3 -c "import secrets; print(secrets.token_urlsafe(24))" > secrets/mongo_root_password
   docker-compose up -d
   curl http://localhost:8081/health   # wait until it answers {"status":"healthy",...}
   ```
   A [local installation](#option-2-local-installation) works too (backend on http://localhost:8000).
2. Create the Python environment of the test client: the backend environment of the [internal unit tests](#setup-test-environment) (`pytest` and `httpx` are in `requirements.txt`).

#### Run tests

From `backendApi`, with the virtual environment activated:
```bash
DAAV_URL=http://localhost:8081 \
DAAV_ADMIN_NEW_PASSWORD='<new admin password>' \
pytest component_tests -v
```

| Variable | Description |
|---|---|
| `DAAV_URL` | URL of the backend (Docker: `http://localhost:8081`, local installation: `http://localhost:8000`). Without it, the tests are skipped |
| `DAAV_ADMIN_USER` | Admin username (default: `admin`) |
| `DAAV_ADMIN_PASSWORD` | Admin password, if it is not the initial one of the password file |
| `DAAV_ADMIN_PASSWORD_FILE` | File holding the initial admin password (default: `secrets/admin_firstlaunch` at the root of the repository; local installation: `backendApi/secrets/admin_firstlaunch`) |
| `DAAV_ADMIN_NEW_PASSWORD` | On a new installation the admin must change the initial password: the tests set this one (at least 8 characters with an uppercase letter, a lowercase letter and a special character). The next runs log in with it, so the same command works every time |

One run sends about 50 requests. The security middleware allows 100 requests per minute from one IP address and then blocks it for a while: wait one minute between two runs (or raise `SECURITY_RATE_LIMIT` on a test installation).

#### Expected results

Test execution report, 2026-12-16, DAAV 2.0.0 running on the Docker stack of this repository (`docker compose up -d --build`), test client Python 3.13 / pytest 9.0.3 / httpx 0.28.1: 16 tests, 16 passed, 0 failed.

```
component_tests/test_daav_component.py::test_tc0_backend_is_healthy PASSED
component_tests/test_daav_component.py::test_tc1_api_documentation_is_served PASSED
component_tests/test_daav_component.py::test_tc2_wrong_password_is_refused PASSED
component_tests/test_daav_component.py::test_tc2_protected_routes_require_a_valid_token PASSED
component_tests/test_daav_component.py::test_tc2_logged_in_user_gets_its_profile PASSED
component_tests/test_daav_component.py::test_tc2_refresh_token_gives_a_new_access_token PASSED
component_tests/test_daav_component.py::test_tc3_created_dataset_is_listed PASSED
component_tests/test_daav_component.py::test_tc3_upload_of_a_forbidden_file_type_is_refused PASSED
component_tests/test_daav_component.py::test_tc4_dataset_content_is_returned PASSED
component_tests/test_daav_component.py::test_tc6_created_workflow_is_stored PASSED
component_tests/test_daav_component.py::test_tc7_workflow_execution_succeeds PASSED
component_tests/test_daav_component.py::test_tc7_workflow_result_is_published_on_the_api_output PASSED
component_tests/test_daav_component.py::test_tc7_api_output_filters_the_result PASSED
component_tests/test_daav_component.py::test_tc7_api_output_requires_the_node_token PASSED
component_tests/test_daav_component.py::test_datasets_and_workflows_of_a_user_are_not_visible_to_another_user PASSED
component_tests/test_daav_component.py::test_deleted_dataset_and_workflow_are_gone PASSED

16 passed
```

## 📖 Documentation

- [Docker Deployment Guide](DOCKER_DEPLOYMENT.md) - Advanced Docker configuration and troubleshooting
- [Project Overview](docs/OVERVIEW.md) - Detailed technical architecture
- [Plugin Development Guide](docs/PLUGGINS.md) - Create custom nodes for the platform
- [Security Guide](docs/SECURITY.md) - Security measures, encryption and configuration
- [Node User Guide](docs/README.md) - How to use each node in the workflow editor
- [Elasticsearch](docs/ELASTICSEARCH.md) - Connect a cluster, dashboard, Elasticsearch input/output nodes and local test cluster
- [Design Document](docs/design-document.md) - Prometheus-X building block design document

## Contributing

Contributions to the Prometheus-X Daav are welcome! If you would like to contribute, please follow these steps:

1. Fork the repository on GitHub.
2. Create a new branch for your feature or bug fix.
3. Make the necessary code changes, adhering to the project's coding style and guidelines.
4. Write appropriate tests to ensure code integrity.
5. Commit your changes and push the branch to your forked repository.
6. Submit a pull request to the main repository, describing your changes in detail.

Please ensure that your contributions align with the project's coding standards, have proper test coverage, and include necessary documentation or updates to existing documentation.

## License

The Prometheus-X Daav is released under the [MIT License](LICENSE.md). You are free to use, modify, and distribute the software as per the terms specified in the license.

## Support

If you encounter any issues or have questions regarding the Prometheus-X Daav, feel free to open an issue on the GitHub repository. The project maintainers and community members will be happy to assist you.
