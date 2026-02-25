"""
Demo script showing FHIR Patient and Prescription management with Pydantic and MongoDB.
Demonstrates storing schemas in MongoDB and validating data against stored schemas.
"""

from datetime import datetime, timedelta, timezone
from models import (
    Patient,
    HumanName,
    Address,
    ContactPoint,
    Prescription,
    MedicationRequest,
    DosageInstruction,
)
from mongodb_handler import MongoDBHandler
from config import settings
from pydantic import ValidationError
import json


def create_sample_patient() -> Patient:
    """Create a sample patient."""
    return Patient(
        name=[
            HumanName(
                use="official",
                family="Doe",
                given=["John"],
                prefix=["Mr."],
            )
        ],
        gender="male",
        birthDate="1980-01-15",
        active=True,
        telecom=[
            ContactPoint(system="phone", value="555-0123", use="mobile"),
            ContactPoint(system="email", value="john.doe@example.com"),
        ],
        address=[
            Address(
                use="home",
                type="both",
                line=["123 Main St", "Apt 4B"],
                city="Springfield",
                state="IL",
                postalCode="62701",
                country="USA",
            )
        ],
        maritalStatus="married",
        identifier=[{"system": "MRN", "value": "MRN-001234"}],
    )


def create_sample_prescription(patient_id: str) -> Prescription:
    """Create a sample prescription."""
    medication_request = MedicationRequest(
        patient=patient_id,
        prescriber="DR-001",
        status="active",
        intent="order",
        medicationCodeableConcept={"text": "Aspirin 500mg"},
        dosageInstruction=[
            DosageInstruction(
                sequence=1,
                text="Take one tablet by mouth twice daily with food",
                route="oral",
                asNeeded=False,
            )
        ],
        reason=["Headache prevention"],
        note=["Patient reports sensitivity to NSAIDs - monitor"],
        dispenseRequest={
            "quantity": 30,
            "unit": "tablets",
            "expectedSupplyDuration": 30,
        },
    )

    return Prescription(
        medicationRequest=medication_request,
        refillsRemaining=3,
        expiresAt=datetime.now(timezone.utc) + timedelta(days=365),
    )


def main():
    """Run the demo."""
    print("=" * 70)
    print("FHIR Patient & Prescription Demo with Pydantic & MongoDB")
    print("Schemas: Stored in MongoDB | Loaded for Runtime Validation")
    print("=" * 70)

    # Display configuration
    settings.display_config()

    # Initialize MongoDB handler with settings from config
    handler = MongoDBHandler(
        connection_string=settings.MONGODB_URI,
        database_name=settings.MONGODB_DATABASE,
    )

    # Connect to MongoDB
    if not handler.connect():
        print("\n⚠ MongoDB is not running. Using Pydantic validation only.")
        print("\nTo run the full demo, start MongoDB locally:")
        print("  mongod --dbpath /path/to/db")
        print("\nDemonstrating Pydantic validation...\n")

        # Still demonstrate Pydantic validation without database
        demo_validation_only()
        return

    print()

    try:
        # Create indexes
        handler.create_indexes()

        # ========== SCHEMA REGISTRATION ==========
        print("\n" + "=" * 70)
        print("STEP 1: Register Pydantic Schemas in MongoDB")
        print("=" * 70)
        handler.initialize_schemas()
        
        # List registered schemas
        print("\n📋 Registered Schemas in MongoDB:")
        schemas = handler.schema_manager.list_schemas()
        for schema_info in schemas:
            print(f"  - {schema_info['name']} (Model: {schema_info['model']})")

        # ========== LOAD SCHEMAS FROM MONGODB ==========
        print("\n" + "=" * 70)
        print("STEP 2: Load Schemas from MongoDB")
        print("=" * 70)
        handler.schema_manager.load_all_schemas()
        print(f"✓ Loaded {len(handler.schema_manager.schema_cache)} schemas from MongoDB")

        # Display schema details
        print("\n📄 Patient Schema (loaded from MongoDB):")
        patient_schema = handler.schema_manager.load_schema("Patient")
        if patient_schema:
            print(f"  Title: {patient_schema.get('title')}")
            print(f"  Fields: {list(patient_schema.get('properties', {}).keys())[:5]}...")
            print(f"  Required: {patient_schema.get('required', [])[:3]}...")

        # ========== DYNAMIC VALIDATION ==========
        print("\n" + "=" * 70)
        print("STEP 3: Create Model & Validate Using Loaded Schemas")
        print("=" * 70)

        # Create a patient
        print("\n📋 Creating Patient...")
        patient = create_sample_patient()
        print(f"✓ Patient created: {patient.name[0].family}, {patient.name[0].given[0]}")

        # Validate using dynamic model created from MongoDB schema
        print("\n✓ Validating patient data against loaded schema...")
        patient_dict = json.loads(patient.model_dump_json())
        is_valid, validated_model, error = handler.validator.validate_data("Patient", patient_dict)
        if is_valid:
            print(f"✓ Validation passed! Created dynamic model with {len(validated_model.__class__.model_fields)} fields")
        else:
            print(f"✗ Validation failed: {error}")

        # Save patient to MongoDB
        patient_id = handler.save_patient(patient)

        # ========== RETRIEVE AND RE-VALIDATE ==========
        print("\n" + "=" * 70)
        print("STEP 4: Retrieve from MongoDB & Re-Validate Against Stored Schema")
        print("=" * 70)

        print("\n📖 Retrieving Patient from MongoDB...")
        retrieved_patient = handler.get_patient(patient_id)
        if retrieved_patient:
            print(f"✓ Retrieved: {retrieved_patient.name[0].given[0]} {retrieved_patient.name[0].family}")
            
            # Validate retrieved data against stored schema
            print("\n✓ Validating retrieved data against stored schema...")
            retrieved_dict = json.loads(retrieved_patient.model_dump_json())
            is_valid, _, error = handler.validator.validate_data("Patient", retrieved_dict)
            if is_valid:
                print("✓ Retrieved data passes schema validation")
            else:
                print(f"✗ Validation error: {error}")

        # ========== PRESCRIPTION WORKFLOW ==========
        print("\n" + "=" * 70)
        print("STEP 5: Prescription Schema Validation")
        print("=" * 70)

        print("\n💊 Creating Prescription...")
        prescription = create_sample_prescription(patient_id)
        print(f"✓ Prescription created: {prescription.medicationRequest.medicationCodeableConcept.get('text')}")

        # Validate using dynamic model
        print("\n✓ Validating prescription against loaded schema...")
        prescription_dict = json.loads(prescription.model_dump_json())
        is_valid, validated_rx, error = handler.validator.validate_data("Prescription", prescription_dict)
        if is_valid:
            print(f"✓ Prescription validation passed!")
            print(f"  Dynamic model fields: {len(validated_rx.__class__.model_fields)}")
        else:
            print(f"✗ Validation failed: {error}")

        handler.save_prescription(prescription)

        # ========== INVALID DATA HANDLING ==========
        print("\n" + "=" * 70)
        print("STEP 6: Validation Error Handling")
        print("=" * 70)

        # Try to validate invalid data
        print("\n🔴 Testing validation with invalid data...")
        invalid_patient = {
            "name": [{"family": "Test"}],
            "active": "yes",  # Should be boolean
            "gender": "male",
        }
        is_valid, _, error = handler.validator.validate_data("Patient", invalid_patient)
        if not is_valid:
            print(f"✓ Correctly caught validation error:")
            print(f"  {error}")

        # ========== SCHEMA INFO & STATS ==========
        print("\n" + "=" * 70)
        print("STEP 7: Schema Information & Statistics")
        print("=" * 70)

        # Get schema metadata
        print("\n📊 Patient Schema Metadata (from MongoDB):")
        schema_info = handler.schema_manager.get_schema_info("Patient")
        if schema_info:
            for key, value in schema_info.items():
                if key not in ["schema"]:
                    print(f"  {key}: {value}")

        # Database statistics
        print("\n📊 Database Statistics:")
        stats = handler.get_stats()
        for key, value in stats.items():
            print(f"  {key}: {value}")

        # ========== EXPORT SCHEMAS ==========
        print("\n" + "=" * 70)
        print("STEP 8: Export Schemas to JSON File")
        print("=" * 70)

        handler.schema_manager.export_schemas("schemas_export.json")
        print("✓ Schemas exported to schemas_export.json")

        # Display exported schemas
        with open("schemas_export.json", "r") as f:
            exported = json.load(f)
        print(f"✓ Exported {len(exported)} schemas")

    finally:
        handler.disconnect()

    print("\n" + "=" * 70)
    print("Demo completed successfully!")
    print("=" * 70)


def demo_validation_only():
    """Demonstrate Pydantic validation without MongoDB."""
    print("🔍 Pydantic Validation Demo (No MongoDB)\n")

    # Create a patient
    print("Creating patient with Pydantic validation...")
    patient = create_sample_patient()
    print(f"✓ Patient created: {patient.name[0].family}, {patient.name[0].given[0]}")
    print(f"  Gender: {patient.gender}")
    print(f"  Birth Date: {patient.birthDate}")
    print(f"  Active: {patient.active}")

    # Create a prescription
    print("\nCreating prescription with Pydantic validation...")
    prescription = create_sample_prescription("patient-123")
    print(f"✓ Prescription created: {prescription.medicationRequest.medicationCodeableConcept['text']}")
    print(f"  Status: {prescription.medicationRequest.status}")
    print(f"  Refills Remaining: {prescription.refillsRemaining}")

    # Demonstrate validation errors
    print("\n🔴 Testing validation with invalid data...")
    try:
        invalid_patient = Patient(
            name=[HumanName(family="Test")],
            active="yes",  # Should be boolean
        )
    except ValidationError as e:
        print(f"✓ Pydantic caught validation error: {e.error_count()} error(s)")
        for error in e.errors():
            print(f"  Field: {error['loc'][0]}, Error: {error['msg']}")

    # JSON Schema info
    print("\n📄 Pydantic JSON Schemas:")
    print(f"  Patient fields: {len(Patient.model_fields)}")
    print(f"  Prescription fields: {len(Prescription.model_fields)}")
    print(f"  MedicationRequest fields: {len(MedicationRequest.model_fields)}")

    # Show serialization
    print("\n✓ Pydantic Serialization:")
    print(f"  Patient JSON keys: {list(patient.model_dump().keys())[:5]}...")
    print(f"  Prescription JSON keys: {list(prescription.model_dump().keys())}")

    print("\n" + "=" * 70)
    print("Pydantic validation demo completed!")
    print("=" * 70)


if __name__ == "__main__":
    main()
