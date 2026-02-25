# FHIR Patient & Prescription Demo with Pydantic and MongoDB

A comprehensive demo project showcasing FHIR-compliant Patient and Prescription schemas using the latest versions of **Pydantic v2** and **MongoDB**.

## Features

- **FHIR-Compliant Schemas**: Patient, MedicationRequest, and Prescription models based on FHIR standards
- **Three-Model Architecture**: Patient, MedicationRequest (core medication order), and Prescription (extended with refills/expiration)
- **Schema Management**: Store Pydantic JSON schemas directly in MongoDB collections
- **Dynamic Object Validation**: Load schemas from MongoDB and validate data at runtime with dynamically created Pydantic models
- **Pydantic v2.12.5**: Full type validation, serialization, and JSON schema generation
- **MongoDB Integration**: Complete CRUD operations for reading/writing FHIR resources
- **Schema Caching**: In-memory schema caching for efficient runtime validation
- **Dynamic Model Creation**: Create Pydantic models on-the-fly from stored JSON schemas
- **JSON Export**: Export patient records with complete prescription history to JSON files
- **Database Statistics**: Query document counts and collection statistics
- **Comprehensive Indexes**: Optimized indexes for common patient and prescription queries
- **Extensible Design**: Easy to add more FHIR resources (Practitioner, Organization, Encounter, etc.)

## Project Structure

```
├── requirements.txt           # Python dependencies
├── models.py                  # Pydantic FHIR models (Patient, Prescription, etc.)
├── schema_manager.py          # MongoDB schema storage and management
├── dynamic_validator.py       # Dynamic model creation and validation
├── mongodb_handler.py         # MongoDB CRUD operations with schema integration
├── config.py                  # Configuration management with environment variables
├── demo.py                    # Complete demo script with schema workflows
├── .env                       # Environment variables (create from .env.example)
├── .env.example               # Template for .env file with all available settings
└── README.md                  # This file
```

## Requirements

- Python 3.9+
- MongoDB 4.4+ (local or remote)

## Dependencies

- **Pydantic 2.12.5**: Type validation and schema generation
- **PyMongo 4.15.5**: MongoDB driver for Python
- **python-dotenv 1.0.1**: Environment variable management

## Installation

### 1. Create a virtual environment

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Copy the example environment file and customize:

```bash
cp .env.example .env
```

Edit `.env` with your MongoDB connection settings:

```env
# MongoDB Configuration
MONGODB_URI=mongodb://localhost:27017
MONGODB_DATABASE=fhir_demo

# Application Settings
LOG_LEVEL=INFO
DEBUG=False
```

**Common MongoDB URIs:**
- Local: `mongodb://localhost:27017`
- Docker: `mongodb://host.docker.internal:27017`
- Atlas: `mongodb+srv://username:password@cluster.mongodb.net/`
- Remote: `mongodb://mongodb-host.example.com:27017`

### 4. Start MongoDB (if not running)

**Using Homebrew (macOS):**
```bash
brew services start mongodb-community
```

**Using Docker:**
```bash
docker run -d -p 27017:27017 --name mongodb mongo:latest
```

**Or download and run locally:**
Download MongoDB from https://www.mongodb.com/try/download/community

## Usage

### Run the demo

```bash
python demo.py
```

The demo will:
1. Connect to MongoDB
2. Create sample Patient and Prescription records
3. Retrieve records and validate with Pydantic
4. Query prescriptions by patient and status
5. Export data to JSON
6. Display database statistics

### Using in your own code

```python
from models import Patient, HumanName, Address, ContactPoint, Prescription, MedicationRequest, DosageInstruction
from mongodb_handler import MongoDBHandler
from config import settings

# Initialize handler with settings from .env file
handler = MongoDBHandler(
    connection_string=settings.MONGODB_URI,
    database_name=settings.MONGODB_DATABASE,
)
handler.connect()

# ===== STEP 1: Register Schemas in MongoDB =====
handler.initialize_schemas()  # Stores Patient, MedicationRequest, and Prescription schemas in MongoDB

# ===== STEP 2: Load Schemas from MongoDB =====
handler.schema_manager.load_all_schemas()  # Load into memory cache

# ===== STEP 3: Validate Data Against Stored Schemas =====
patient_data = {
    "name": [{"family": "Doe", "given": ["John"]}],
    "gender": "male",
    "active": True
}

# Validate using dynamic Pydantic model created from stored schema
is_valid, validated_model, error = handler.validator.validate_data("Patient", patient_data)
if is_valid:
    print(f"Valid! Fields: {validated_model.model_fields}")
else:
    print(f"Invalid: {error}")

# ===== STEP 4: Create and Save Data =====
patient = Patient(
    name=[HumanName(family="Doe", given=["John"])],
    gender="male",
    active=True
)
patient_id = handler.save_patient(patient)

# ===== STEP 5: Retrieve and Re-validate =====
retrieved = handler.get_patient(patient_id)
retrieved_dict = retrieved.model_dump()

# Validate retrieved data against stored schema
is_valid, _, error = handler.validator.validate_data("Patient", retrieved_dict)
print(f"Retrieved data valid: {is_valid}")

handler.disconnect()
```

### Using configuration in your code

```python
from config import settings

# Access settings
print(f"Database: {settings.MONGODB_DATABASE}")
print(f"Debug mode: {settings.DEBUG}")

# Get MongoDB config as dictionary
mongo_config = settings.get_mongodb_config()
handler = MongoDBHandler(**mongo_config)

# Display current configuration
settings.display_config()
```

The typical workflow is:

1. **Register**: Pydantic models → JSON schemas → MongoDB storage
2. **Load**: Read schemas from MongoDB into memory cache
3. **Validate**: Validate incoming data using dynamically created Pydantic models
4. **Persist**: Save validated data to MongoDB
5. **Verify**: Retrieve and re-validate data against stored schemas

## Models

### Patient
FHIR Patient resource with support for:
- Multiple names (HumanName)
- Multiple contact points (phone, email, etc.)
- Addresses
- Identifiers (MRN, SSN, etc.)
- Status and demographics

### MedicationRequest
FHIR MedicationRequest resource with:
- Medication details
- Dosage instructions
- Status tracking
- Patient and prescriber references
- Authored date and timing

### Prescription
Extended prescription model combining:
- Embedded MedicationRequest object
- Refills remaining
- Prescription expiration date

### Key FHIR Models

#### HumanName
For representing person names with support for:
- Use types (usual, official, temp, nickname, etc.)
- Family and given names
- Prefixes and suffixes

#### ContactPoint
For phone, email, fax, and other contact details:
- System type (phone, email, pager, url, etc.)
- Use context (home, work, mobile, etc.)

#### Address
For postal and physical addresses:
- Type (postal, physical, billing)
- Street lines, city, state, postal code, country

#### DosageInstruction
For medication dosage:
- Sequence and timing information
- Route of administration
- Dosing instructions

### Validation Features
- Type checking and coercion
- Required field validation
- Enum validation (status, gender, intent, etc.)
- Custom field descriptions with FHIR references
- DateTime handling with timezone support
- Nested model validation (DosageInstruction, ContactPoint, Address, HumanName)

## MongoDB Collections

### patients
- Indexed on: identifier, name, birthDate, gender
- Documents store validated Patient objects

### prescriptions
- Indexed on: medicationRequest.patient, medicationRequest.prescriber, medicationRequest.status, medicationRequest.authoredOn
- Documents store validated Prescription objects with embedded MedicationRequest

### schemas
- Stores JSON schema definitions for all FHIR models (Patient, MedicationRequest, Prescription)
- Schema structure:
  ```json
  {
    "name": "Patient",
    "version": "1.0",
    "pydantic_version": "2.12.5",
    "schema": { ... JSON Schema ... },
    "model": "Patient",
    "description": "FHIR Patient resource with Pydantic validation.",
    "registeredAt": timestamp,
    "updatedAt": timestamp
  }
  ```

## API Reference

### MongoDBHandler

#### Connection
- `connect()` - Connect to MongoDB and initialize schema management
- `disconnect()` - Close connection
- `create_indexes()` - Create database indexes
- `initialize_schemas()` - Register Patient, MedicationRequest, and Prescription schemas in MongoDB

#### Patient Operations
- `save_patient(patient: Patient) -> str` - Save patient, returns ID
- `get_patient(patient_id: str) -> Optional[Patient]` - Retrieve by ID
- `get_patients_by_name(family_name: str) -> List[Patient]` - Find by family name
- `update_patient(patient_id: str, patient: Patient) -> bool` - Update patient
- `delete_patient(patient_id: str) -> bool` - Delete patient

#### Prescription Operations
- `save_prescription(prescription: Prescription) -> str` - Save prescription with MedicationRequest, returns ID
- `get_prescription(prescription_id: str) -> Optional[Prescription]` - Retrieve by ID
- `get_prescriptions_by_patient(patient_id: str) -> List[Prescription]` - Get all for patient
- `get_prescriptions_by_status(status: str) -> List[Prescription]` - Get by status
- `update_prescription(prescription_id: str, prescription: Prescription) -> bool` - Update prescription
- `delete_prescription(prescription_id: str) -> bool` - Delete prescription

#### Utility
- `export_to_json(patient_id: str, output_file: str)` - Export to JSON
- `get_stats() -> Dict[str, Any]` - Get database stats

### SchemaManager

Manages Pydantic JSON schemas stored in MongoDB.

#### Schema Registration & Loading
- `register_schema(model: Type[BaseModel], schema_name: str) -> str` - Register a Pydantic model's JSON schema
- `load_schema(schema_name: str) -> Optional[Dict[str, Any]]` - Load a schema from MongoDB (with cache)
- `load_all_schemas() -> Dict[str, Dict[str, Any]]` - Load all schemas from MongoDB into cache
- `list_schemas() -> list` - List all registered schemas with metadata

#### Schema Operations
- `validate_against_schema(schema_name: str, data: Dict[str, Any]) -> tuple[bool, Optional[str]]` - Basic schema validation
- `get_schema_info(schema_name: str) -> Optional[Dict[str, Any]]` - Get schema metadata
- `delete_schema(schema_name: str) -> bool` - Delete a schema
- `export_schemas(output_file: str)` - Export all schemas to JSON file
- `import_schemas(input_file: str)` - Import schemas from JSON file

### DynamicModelValidator

Dynamically creates and uses Pydantic models from stored MongoDB schemas.

#### Model Creation & Validation
- `create_dynamic_model(schema_name: str) -> Optional[Type[BaseModel]]` - Create a Pydantic model from stored schema
- `validate_data(schema_name: str, data: Dict[str, Any]) -> tuple[bool, Optional[BaseModel], Optional[str]]` - Validate data and return results
- `validate_and_deserialize(schema_name: str, data: Dict[str, Any]) -> Optional[BaseModel]` - Validate and return model (raises on error)
- `validate_document(collection_name: str, document: Dict[str, Any]) -> tuple[bool, Optional[str]]` - Validate MongoDB document

#### Utilities
- `get_model_info(schema_name: str) -> Optional[Dict[str, Any]]` - Get information about a dynamic model

## Pydantic Features Used

- **BaseModel**: Type-safe models with validation
- **Field**: Descriptions and constraints
- **EmailStr**: Email validation
- **Optional/List**: Type composition
- **Validators**: Custom validation logic
- **Config.json_schema_extra**: Example schemas
- **model_dump()**: Serialization to dict
- **model_dump_json()**: Serialization to JSON string
- **model_json_schema()**: Generate JSON Schema
- **create_model()**: Dynamic model creation at runtime
- **ValidationError**: Error handling and reporting

## Schema Storage & Management Workflow

### Architecture

```
┌─────────────────┐
│  Pydantic v2    │
│   Models        │
└────────┬────────┘
         │
         │ model_json_schema()
         ▼
┌─────────────────┐
│  JSON Schema    │
│  Definitions    │
└────────┬────────┘
         │
         │ register_schema()
         ▼
┌─────────────────┐
│   MongoDB       │
│  "schemas" coll │
└────────┬────────┘
         │
         │ load_all_schemas()
         ▼
┌─────────────────┐
│  In-Memory      │
│  Schema Cache   │
└────────┬────────┘
         │
         │ create_dynamic_model()
         ▼
┌─────────────────┐
│  Dynamic        │
│  Pydantic Model │
└────────┬────────┘
         │
         │ validate_data()
         ▼
┌─────────────────┐
│  Validated      │
│  Objects        │
└─────────────────┘
```

### Workflow Steps

1. **Definition**: Create Pydantic models with full type hints
2. **Registration**: Call `initialize_schemas()` to store JSON schemas in MongoDB
3. **Caching**: Load schemas into memory with `load_all_schemas()`
4. **Dynamic Creation**: Create Pydantic models on-the-fly from stored schemas
5. **Validation**: Validate data against dynamically created models
6. **Runtime**: Schemas can be updated/modified without code changes

## Extending the Demo

### Add a New FHIR Resource

1. **Define the Pydantic model** in [models.py](models.py) with proper FHIR compliance:

```python
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List
from models import HumanName

class Practitioner(BaseModel):
    id: Optional[str] = None
    name: List[HumanName]
    qualification: Optional[List[dict]] = None
    createdAt: datetime = Field(default_factory=datetime.utcnow)
```

2. **Register the schema** in your code:

```python
handler.initialize_schemas()  # Will now include Practitioner
# Or manually:
handler.schema_manager.register_schema(Practitioner, "Practitioner")
```

3. **Use for validation**:

```python
practitioner_data = {
    "name": [{"family": "Smith", "given": ["Dr.  John"]}],
}
is_valid, model, error = handler.validator.validate_data("Practitioner", practitioner_data)
```

### Custom Validation Logic

You can add custom validators to Pydantic models:

```python
from pydantic import field_validator

class Patient(BaseModel):
    birthDate: Optional[str] = None
    
    @field_validator('birthDate')
    @classmethod
    def validate_birth_date(cls, v):
        if v and len(v) != 10:
            raise ValueError('Date must be YYYY-MM-DD format')
        return v
```

### Modify Schemas at Runtime

```python
# Load a schema
schema = handler.schema_manager.load_schema("Patient")

# Update and store new version
new_doc = {
    "name": "Patient",
    "version": "2.0",  # Increment version
    "schema": schema,  # Modified schema
    "registeredAt": datetime.utcnow(),
}
handler.schema_manager.schemas_collection.update_one(
    {"name": "Patient"},
    {"$set": new_doc}
)

# Clear cache to force reload
handler.schema_manager.schema_cache.clear()
```

## Troubleshooting

### MongoDB connection fails
- Ensure MongoDB is running: `brew services list` (macOS)
- Check connection string in code
- Verify firewall settings for port 27017

### Schema validation errors
- Ensure schemas are registered: `handler.initialize_schemas()`
- Load schemas into cache: `handler.schema_manager.load_all_schemas()`
- Check schema name matches model: `handler.schema_manager.list_schemas()`

### Schema not found in MongoDB
- Verify the schema was registered: `db.schemas.find({ "name": "Patient" })`
- Check schema name spelling (case-sensitive)
- Re-register: `handler.schema_manager.register_schema(Patient, "Patient")`

### Pydantic validation errors
- Check required fields in models
- Verify data types match schema
- Review error messages for field names
- Enable debug output in validator

### Dynamic model creation fails
- Ensure schema is loaded in cache: `handler.schema_manager.schema_cache`
- Check schema has `properties` section
- Verify schema JSON is valid

### Performance issues
- Ensure indexes are created with `create_indexes()`
- Check schema cache is populated: `handler.schema_manager.load_all_schemas()`
- Consider batch operations for many records
- Review MongoDB query performance with `explain()`

## License

This demo is provided as-is for educational purposes.

## References

- [Pydantic Documentation](https://docs.pydantic.dev/)
- [FHIR Standard](https://www.hl7.org/fhir/)
- [MongoDB Python Driver](https://pymongo.readthedocs.io/)
- [HL7 FHIR Patient Resource](https://www.hl7.org/fhir/patient.html)
- [HL7 FHIR MedicationRequest Resource](https://www.hl7.org/fhir/medicationrequest.html)
