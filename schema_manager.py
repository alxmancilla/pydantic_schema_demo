"""
Schema management for Pydantic models.
Stores JSON schemas in MongoDB and provides dynamic validation.
"""

import json
from typing import Dict, Any, Optional, Type
from pydantic import BaseModel, ValidationError
from datetime import datetime, timezone


class SchemaManager:
    """
    Manages Pydantic JSON schemas stored in MongoDB.
    Supports loading schemas for dynamic validation.
    """

    def __init__(self, db):
        """Initialize with MongoDB database instance."""
        self.db = db
        self.schemas_collection = db["schemas"]
        self.schema_cache: Dict[str, Dict[str, Any]] = {}

    def register_schema(self, model: Type[BaseModel], schema_name: str) -> str:
        """
        Register a Pydantic model's JSON schema in MongoDB.
        
        Args:
            model: Pydantic BaseModel class
            schema_name: Unique name for the schema (e.g., 'Patient', 'Prescription')
            
        Returns:
            The MongoDB document ID
        """
        json_schema = model.model_json_schema()

        schema_doc = {
            "name": schema_name,
            "version": "1.0",
            "pydantic_version": "2.9.2",
            "schema": json_schema,
            "model": model.__name__,
            "description": model.__doc__ or "",
            "registeredAt": datetime.now(timezone.utc),
            "updatedAt": datetime.now(timezone.utc),
        }

        # Update if exists, insert if new
        result = self.schemas_collection.update_one(
            {"name": schema_name},
            {"$set": schema_doc},
            upsert=True,
        )

        # Cache the schema
        self.schema_cache[schema_name] = json_schema

        doc_id = (
            result.upserted_id
            if result.upserted_id
            else self.schemas_collection.find_one({"name": schema_name})["_id"]
        )

        print(f"✓ Schema registered: {schema_name} (ID: {doc_id})")
        return str(doc_id)

    def load_schema(self, schema_name: str) -> Optional[Dict[str, Any]]:
        """
        Load a schema from MongoDB.
        Uses cache if available.
        
        Args:
            schema_name: Name of the schema to load
            
        Returns:
            The JSON schema dictionary or None if not found
        """
        # Check cache first
        if schema_name in self.schema_cache:
            return self.schema_cache[schema_name]

        # Load from MongoDB
        doc = self.schemas_collection.find_one({"name": schema_name})
        if doc:
            schema = doc.get("schema")
            self.schema_cache[schema_name] = schema
            return schema

        return None

    def load_all_schemas(self) -> Dict[str, Dict[str, Any]]:
        """Load all schemas from MongoDB into cache."""
        docs = list(self.schemas_collection.find())
        for doc in docs:
            schema_name = doc.get("name")
            schema = doc.get("schema")
            if schema_name and schema:
                self.schema_cache[schema_name] = schema

        print(f"✓ Loaded {len(docs)} schemas into cache")
        return self.schema_cache

    def validate_against_schema(
        self, schema_name: str, data: Dict[str, Any]
    ) -> tuple[bool, Optional[str]]:
        """
        Validate data against a stored schema.
        
        Args:
            schema_name: Name of the schema to validate against
            data: Dictionary data to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        schema = self.load_schema(schema_name)
        if not schema:
            return False, f"Schema '{schema_name}' not found"

        # For full validation with Pydantic, we'd need the model class
        # For now, do basic schema structure validation
        required_fields = schema.get("required", [])
        properties = schema.get("properties", {})

        # Check required fields
        for field in required_fields:
            if field not in data:
                return False, f"Missing required field: {field}"

        # Check field types (basic validation)
        for field, value in data.items():
            if field not in properties:
                continue

            prop_schema = properties[field]
            expected_type = prop_schema.get("type")

            if expected_type and not self._type_matches(value, expected_type):
                return (
                    False,
                    f"Field '{field}' has invalid type. Expected {expected_type}, got {type(value).__name__}",
                )

        return True, None

    def _type_matches(self, value: Any, expected_type: str) -> bool:
        """Check if a value matches the expected JSON schema type."""
        type_mapping = {
            "string": str,
            "number": (int, float),
            "integer": int,
            "boolean": bool,
            "array": list,
            "object": dict,
            "null": type(None),
        }

        expected_python_type = type_mapping.get(expected_type)
        if expected_python_type is None:
            return True  # Unknown type, skip validation

        return isinstance(value, expected_python_type)

    def get_schema_info(self, schema_name: str) -> Optional[Dict[str, Any]]:
        """Get metadata about a stored schema."""
        doc = self.schemas_collection.find_one({"name": schema_name})
        if not doc:
            return None

        doc.pop("_id", None)
        doc.pop("schema", None)  # Exclude full schema in info
        return doc

    def list_schemas(self) -> list:
        """List all registered schemas."""
        docs = list(
            self.schemas_collection.find(
                {}, {"name": 1, "model": 1, "version": 1, "updatedAt": 1}
            )
        )
        return [{"name": d.get("name"), "model": d.get("model"), "version": d.get("version")} for d in docs]

    def delete_schema(self, schema_name: str) -> bool:
        """Delete a schema from MongoDB."""
        result = self.schemas_collection.delete_one({"name": schema_name})
        if result.deleted_count > 0:
            if schema_name in self.schema_cache:
                del self.schema_cache[schema_name]
            print(f"✓ Schema deleted: {schema_name}")
            return True
        return False

    def export_schemas(self, output_file: str):
        """Export all schemas to a JSON file."""
        schemas = {}
        for schema_name, schema in self.schema_cache.items():
            schemas[schema_name] = schema

        with open(output_file, "w") as f:
            json.dump(schemas, f, indent=2)

        print(f"✓ Schemas exported to {output_file}")

    def import_schemas(self, input_file: str):
        """Import schemas from a JSON file."""
        with open(input_file, "r") as f:
            schemas = json.load(f)

        for schema_name, schema in schemas.items():
            doc = {
                "name": schema_name,
                "version": "1.0",
                "pydantic_version": "2.9.2",
                "schema": schema,
                "model": schema.get("title", ""),
                "description": schema.get("description", ""),
                "registeredAt": datetime.now(timezone.utc),
                "updatedAt": datetime.now(timezone.utc),
            }
            self.schemas_collection.update_one(
                {"name": schema_name},
                {"$set": doc},
                upsert=True,
            )
            self.schema_cache[schema_name] = schema

        print(f"✓ Imported {len(schemas)} schemas from {input_file}")
