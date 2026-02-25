"""
MongoDB handler for FHIR resources.
Handles read/write operations for Patient and Prescription schemas.
Integrates schema management and dynamic validation.
"""

from typing import Optional, List, Dict, Any
from pymongo import MongoClient
from pymongo.errors import ServerSelectionTimeoutError
from models import Patient, Prescription, MedicationRequest
from schema_manager import SchemaManager
from dynamic_validator import DynamicModelValidator
import json
from datetime import datetime, timezone


class MongoDBHandler:
    """Handler for MongoDB operations with Pydantic models."""

    def __init__(
        self,
        connection_string: str = "mongodb://localhost:27017",
        database_name: str = "fhir_demo",
        timeout: int = 5000,
    ):
        """Initialize MongoDB connection."""
        self.connection_string = connection_string
        self.database_name = database_name
        self.timeout = timeout
        self.client = None
        self.db = None
        self.schema_manager = None
        self.validator = None

    def connect(self) -> bool:
        """Establish connection to MongoDB."""
        try:
            self.client = MongoClient(
                self.connection_string,
                serverSelectionTimeoutMS=self.timeout,
            )
            # Verify connection
            self.client.admin.command("ping")
            self.db = self.client[self.database_name]
            
            # Initialize schema management
            self.schema_manager = SchemaManager(self.db)
            self.validator = DynamicModelValidator(self.schema_manager)
            
            print(f"✓ Connected to MongoDB: {self.database_name}")
            return True
        except ServerSelectionTimeoutError:
            print(f"✗ Failed to connect to MongoDB at {self.connection_string}")
            return False
        except Exception as e:
            print(f"✗ Connection error: {e}")
            return False

    def disconnect(self):
        """Close MongoDB connection."""
        if self.client:
            self.client.close()
            print("✓ Disconnected from MongoDB")

    def create_indexes(self):
        """Create indexes for better query performance."""
        if self.db is None:
            return

        # Patient collection indexes
        patients = self.db["patients"]
        patients.create_index("identifier.value")
        patients.create_index("name.family")
        patients.create_index("birthDate")
        patients.create_index("gender")

        # Prescriptions collection indexes
        prescriptions = self.db["prescriptions"]
        prescriptions.create_index("medicationRequest.patient")
        prescriptions.create_index("medicationRequest.prescriber")
        prescriptions.create_index("medicationRequest.status")
        prescriptions.create_index("medicationRequest.authoredOn")

        print("✓ Indexes created")

    def initialize_schemas(self):
        """Initialize and register all FHIR schemas in MongoDB."""
        if not self.schema_manager:
            raise RuntimeError("Not connected to MongoDB")

        # Register Patient schema
        self.schema_manager.register_schema(Patient, "Patient")

        # Register Prescription schema
        self.schema_manager.register_schema(Prescription, "Prescription")

        # Register MedicationRequest schema
        self.schema_manager.register_schema(MedicationRequest, "MedicationRequest")

        print("✓ All schemas registered and stored in MongoDB")

    # ============ Patient Operations ============

    def save_patient(self, patient: Patient) -> str:
        """Save a Patient to MongoDB and return the inserted ID."""
        if self.db is None:
            raise RuntimeError("Not connected to MongoDB")

        collection = self.db["patients"]
        patient_dict = patient.model_dump(by_alias=True)

        result = collection.insert_one(patient_dict)
        patient_id = str(result.inserted_id)

        # Update the patient's ID in the database
        collection.update_one(
            {"_id": result.inserted_id},
            {"$set": {"id": patient_id}},
        )

        print(f"✓ Patient saved with ID: {patient_id}")
        return patient_id

    def get_patient(self, patient_id: str) -> Optional[Patient]:
        """Retrieve a Patient by ID and validate with Pydantic."""
        if self.db is None:
            raise RuntimeError("Not connected to MongoDB")

        collection = self.db["patients"]
        patient_doc = collection.find_one({"id": patient_id})

        if patient_doc:
            # Remove MongoDB's _id field for cleaner validation
            patient_doc.pop("_id", None)
            return Patient(**patient_doc)
        return None

    def get_patients_by_name(self, family_name: str) -> List[Patient]:
        """Find patients by family name."""
        if self.db is None:
            raise RuntimeError("Not connected to MongoDB")

        collection = self.db["patients"]
        patients_docs = list(
            collection.find({"name.family": family_name})
        )

        patients = []
        for doc in patients_docs:
            doc.pop("_id", None)
            patients.append(Patient(**doc))
        return patients

    def update_patient(self, patient_id: str, patient: Patient) -> bool:
        """Update a Patient in MongoDB."""
        if self.db is None:
            raise RuntimeError("Not connected to MongoDB")

        patient.updatedAt = datetime.now(timezone.utc)
        collection = self.db["patients"]
        patient_dict = patient.model_dump(by_alias=True)

        result = collection.update_one(
            {"id": patient_id},
            {"$set": patient_dict},
        )

        if result.modified_count > 0:
            print(f"✓ Patient {patient_id} updated")
            return True
        return False

    def delete_patient(self, patient_id: str) -> bool:
        """Delete a Patient from MongoDB."""
        if self.db is None:
            raise RuntimeError("Not connected to MongoDB")

        collection = self.db["patients"]
        result = collection.delete_one({"id": patient_id})

        if result.deleted_count > 0:
            print(f"✓ Patient {patient_id} deleted")
            return True
        return False

    # ============ Prescription Operations ============

    def save_prescription(self, prescription: Prescription) -> str:
        """Save a Prescription to MongoDB and return the inserted ID."""
        if self.db is None:
            raise RuntimeError("Not connected to MongoDB")

        collection = self.db["prescriptions"]
        prescription_dict = prescription.model_dump(by_alias=True)

        result = collection.insert_one(prescription_dict)
        prescription_id = str(result.inserted_id)

        # Update the medication request's ID
        collection.update_one(
            {"_id": result.inserted_id},
            {"$set": {"medicationRequest.id": prescription_id}},
        )

        print(f"✓ Prescription saved with ID: {prescription_id}")
        return prescription_id

    def get_prescription(self, prescription_id: str) -> Optional[Prescription]:
        """Retrieve a Prescription by ID and validate with Pydantic."""
        if self.db is None:
            raise RuntimeError("Not connected to MongoDB")

        collection = self.db["prescriptions"]
        prescription_doc = collection.find_one(
            {"medicationRequest.id": prescription_id}
        )

        if prescription_doc:
            prescription_doc.pop("_id", None)
            return Prescription(**prescription_doc)
        return None

    def get_prescriptions_by_patient(self, patient_id: str) -> List[Prescription]:
        """Get all prescriptions for a patient."""
        if self.db is None:
            raise RuntimeError("Not connected to MongoDB")

        collection = self.db["prescriptions"]
        prescriptions_docs = list(
            collection.find({"medicationRequest.patient": patient_id})
        )

        prescriptions = []
        for doc in prescriptions_docs:
            doc.pop("_id", None)
            prescriptions.append(Prescription(**doc))
        return prescriptions

    def get_prescriptions_by_status(self, status: str) -> List[Prescription]:
        """Get all prescriptions with a specific status."""
        if self.db is None:
            raise RuntimeError("Not connected to MongoDB")

        collection = self.db["prescriptions"]
        prescriptions_docs = list(
            collection.find({"medicationRequest.status": status})
        )

        prescriptions = []
        for doc in prescriptions_docs:
            doc.pop("_id", None)
            prescriptions.append(Prescription(**doc))
        return prescriptions

    def update_prescription(
        self, prescription_id: str, prescription: Prescription
    ) -> bool:
        """Update a Prescription in MongoDB."""
        if self.db is None:
            raise RuntimeError("Not connected to MongoDB")

        prescription.medicationRequest.updatedAt = datetime.now(timezone.utc)
        collection = self.db["prescriptions"]
        prescription_dict = prescription.model_dump(by_alias=True)

        result = collection.update_one(
            {"medicationRequest.id": prescription_id},
            {"$set": prescription_dict},
        )

        if result.modified_count > 0:
            print(f"✓ Prescription {prescription_id} updated")
            return True
        return False

    def delete_prescription(self, prescription_id: str) -> bool:
        """Delete a Prescription from MongoDB."""
        if self.db is None:
            raise RuntimeError("Not connected to MongoDB")

        collection = self.db["prescriptions"]
        result = collection.delete_one({"medicationRequest.id": prescription_id})

        if result.deleted_count > 0:
            print(f"✓ Prescription {prescription_id} deleted")
            return True
        return False

    # ============ Utility Operations ============

    def export_to_json(self, patient_id: str, output_file: str):
        """Export a patient and their prescriptions to JSON."""
        if self.db is None:
            raise RuntimeError("Not connected to MongoDB")

        patient = self.get_patient(patient_id)
        if not patient:
            print(f"✗ Patient {patient_id} not found")
            return

        prescriptions = self.get_prescriptions_by_patient(patient_id)

        export_data = {
            "patient": json.loads(patient.model_dump_json()),
            "prescriptions": [
                json.loads(p.model_dump_json()) for p in prescriptions
            ],
        }

        with open(output_file, "w") as f:
            json.dump(export_data, f, indent=2, default=str)

        print(f"✓ Exported to {output_file}")

    def get_stats(self) -> Dict[str, Any]:
        """Get basic statistics about the database."""
        if self.db is None:
            raise RuntimeError("Not connected to MongoDB")

        patient_count = self.db["patients"].count_documents({})
        prescription_count = self.db["prescriptions"].count_documents({})

        return {
            "patients": patient_count,
            "prescriptions": prescription_count,
            "database": self.database_name,
        }
