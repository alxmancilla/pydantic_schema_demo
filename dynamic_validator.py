"""
Dynamic validator using stored MongoDB schemas and Pydantic models.
Provides runtime validation against schemas loaded from MongoDB.
"""

from typing import Dict, Any, Type, Optional
from pydantic import BaseModel, create_model, ValidationError, Field
from pydantic.fields import FieldInfo
from datetime import datetime


class DynamicModelValidator:
    """
    Dynamically validates data using Pydantic models created from MongoDB schemas.
    """

    def __init__(self, schema_manager):
        """Initialize with a SchemaManager instance."""
        self.schema_manager = schema_manager
        self.dynamic_models: Dict[str, Type[BaseModel]] = {}

    def create_dynamic_model(self, schema_name: str) -> Optional[Type[BaseModel]]:
        """
        Create a Pydantic model dynamically from a MongoDB schema.
        
        Args:
            schema_name: Name of the schema to build from
            
        Returns:
            A Pydantic BaseModel class or None if schema not found
        """
        # Check cache
        if schema_name in self.dynamic_models:
            return self.dynamic_models[schema_name]

        schema = self.schema_manager.load_schema(schema_name)
        if not schema:
            return None

        # Extract field information from JSON schema
        fields: Dict[str, Any] = {}
        properties = schema.get("properties", {})
        required = set(schema.get("required", []))

        for field_name, field_schema in properties.items():
            field_type = self._get_python_type(field_schema)
            is_required = field_name in required

            if not is_required:
                field_type = Optional[field_type]

            # Create field with description
            description = field_schema.get("description", "")
            fields[field_name] = (field_type, Field(None if not is_required else ..., description=description))

        # Create dynamic model
        model_name = schema.get("title", schema_name)
        dynamic_model = create_model(
            model_name,
            __base__=BaseModel,
            **fields,
        )

        # Cache it
        self.dynamic_models[schema_name] = dynamic_model
        return dynamic_model

    def validate_data(
        self, schema_name: str, data: Dict[str, Any]
    ) -> tuple[bool, Optional[BaseModel], Optional[str]]:
        """
        Validate data using a stored schema.
        
        Args:
            schema_name: Name of the schema to validate against
            data: Dictionary data to validate
            
        Returns:
            Tuple of (is_valid, model_instance, error_message)
        """
        model = self.create_dynamic_model(schema_name)
        if not model:
            return False, None, f"Schema '{schema_name}' not found"

        try:
            instance = model(**data)
            return True, instance, None
        except ValidationError as e:
            return False, None, str(e)

    def validate_and_deserialize(
        self, schema_name: str, data: Dict[str, Any]
    ) -> Optional[BaseModel]:
        """
        Validate data and return the deserialized model.
        Raises ValidationError if validation fails.
        
        Args:
            schema_name: Name of the schema to validate against
            data: Dictionary data to validate
            
        Returns:
            The validated Pydantic model instance
        """
        is_valid, model, error = self.validate_data(schema_name, data)
        if not is_valid:
            raise ValidationError(error)
        return model

    def validate_document(
        self, collection_name: str, document: Dict[str, Any]
    ) -> tuple[bool, Optional[str]]:
        """
        Validate a MongoDB document using the schema matching the collection name.
        
        Args:
            collection_name: Name of the collection (used to find corresponding schema)
            document: The MongoDB document to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        # Determine schema name from collection name
        # e.g., 'patients' -> 'Patient', 'prescriptions' -> 'Prescription'
        schema_name = self._collection_to_schema_name(collection_name)

        is_valid, _, error = self.validate_data(schema_name, document)
        return is_valid, error

    @staticmethod
    def _collection_to_schema_name(collection_name: str) -> str:
        """Convert collection name to schema name."""
        # Remove trailing 's' and capitalize
        if collection_name.endswith("s"):
            return collection_name[:-1].capitalize()
        return collection_name.capitalize()

    def _get_python_type(self, field_schema: Dict[str, Any]) -> Type:
        """Convert JSON schema type to Python type."""
        from typing import Any
        
        schema_type = field_schema.get("type")
        
        type_mapping = {
            "string": str,
            "number": float,
            "integer": int,
            "boolean": bool,
            "array": list,
            "object": dict,
            "null": type(None),
        }

        if schema_type in type_mapping:
            return type_mapping[schema_type]

        # Check for special string formats
        if schema_type == "string":
            string_format = field_schema.get("format")
            if string_format == "date-time":
                return datetime
            elif string_format == "date":
                return str
            elif string_format == "email":
                return str

        # Default to Any for unknown types to allow flexible validation
        return Any

    def get_model_info(self, schema_name: str) -> Optional[Dict[str, Any]]:
        """Get information about a dynamically created model."""
        model = self.create_dynamic_model(schema_name)
        if not model:
            return None

        return {
            "name": model.__name__,
            "fields": len(model.model_fields),
            "field_names": list(model.model_fields.keys()),
            "schema": model.model_json_schema(),
        }
