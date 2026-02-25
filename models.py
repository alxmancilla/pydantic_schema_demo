"""
FHIR-inspired Pydantic models for Patient and Prescription validation.
Using Pydantic v2 with dynamic validation and serialization.
"""

from datetime import datetime, timezone
from typing import Optional, List
from enum import Enum
from pydantic import BaseModel, Field, EmailStr, validator


class ContactPoint(BaseModel):
    """FHIR ContactPoint - representing phone, email, etc."""
    system: str = Field(..., description="phone | fax | email | pager | url | sms | other")
    value: str = Field(..., description="The actual contact point details")
    use: Optional[str] = Field(None, description="home | work | temp | old | mobile")


class Address(BaseModel):
    """FHIR Address - representing postal address."""
    use: Optional[str] = Field(None, description="home | work | temp | old | billing")
    type: Optional[str] = Field(None, description="postal | physical | both")
    text: Optional[str] = Field(None, description="Text representation of the address")
    line: Optional[List[str]] = Field(None, description="Street address")
    city: Optional[str] = None
    state: Optional[str] = None
    postalCode: Optional[str] = None
    country: Optional[str] = None


class HumanName(BaseModel):
    """FHIR HumanName - representing person name."""
    use: Optional[str] = Field(None, description="usual | official | temp | nickname | anonymous | old | maiden")
    text: Optional[str] = Field(None, description="Text representation of the name")
    family: Optional[str] = None
    given: Optional[List[str]] = None
    prefix: Optional[List[str]] = None
    suffix: Optional[List[str]] = None


class Patient(BaseModel):
    """FHIR Patient resource with Pydantic validation."""
    id: Optional[str] = Field(None, description="Logical id of this artifact")
    identifier: Optional[List[dict]] = Field(None, description="Patient identifiers (MRN, SSN, etc)")
    active: bool = Field(True, description="Whether this patient record is in use")
    name: List[HumanName] = Field(..., description="A name associated with the patient")
    telecom: Optional[List[ContactPoint]] = Field(None, description="A contact detail for the individual")
    gender: Optional[str] = Field(None, description="male | female | other | unknown")
    birthDate: Optional[str] = Field(None, description="The date of birth for the patient")
    address: Optional[List[Address]] = Field(None, description="Addresses for the individual")
    maritalStatus: Optional[str] = Field(None, description="Marital (civil) status of a patient")
    deceased: Optional[bool] = Field(None, description="Indicates if the patient is deceased")
    contact: Optional[List[dict]] = Field(None, description="A contact party (e.g. guardian, partner)")
    generalPractitioner: Optional[List[str]] = Field(None, description="Patient's nominated primary care provider")
    createdAt: datetime = Field(default_factory=datetime.utcnow)
    updatedAt: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        json_schema_extra = {
            "example": {
                "name": [{"given": ["John"], "family": "Doe"}],
                "gender": "male",
                "birthDate": "1980-01-01",
                "active": True,
            }
        }


class DosageInstruction(BaseModel):
    """FHIR DosageInstruction - how medication should be taken."""
    sequence: Optional[int] = None
    text: str = Field(..., description="Free text dosage instructions")
    timing: Optional[dict] = Field(None, description="When medication should be administered")
    asNeeded: Optional[bool] = Field(None, description="Take 'as needed' (true)")
    route: Optional[str] = Field(None, description="How the medication enters the body")
    dose: Optional[dict] = Field(None, description="Amount of medication")


class MedicationRequest(BaseModel):
    """FHIR MedicationRequest resource."""
    id: Optional[str] = Field(None, description="Logical id of this artifact")
    identifier: Optional[List[dict]] = Field(None, description="Identifiers associated with this prescription")
    status: str = Field("active", description="active | on-hold | cancelled | completed | entered-in-error | stopped | unknown")
    intent: str = Field("order", description="Reason for request - proposal | plan | order | original-order | reflex-order | filler-order | instance-order | option")
    patient: str = Field(..., description="Who or what this is about (Patient ID)")
    prescriber: str = Field(..., description="Who ordered this medication (Practitioner ID)")
    medicationCodeableConcept: Optional[dict] = Field(None, description="Medication being requested")
    authoredOn: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), description="When request was initially authored")
    dosageInstruction: Optional[List[DosageInstruction]] = Field(None, description="How the medication should be taken")
    dispenseRequest: Optional[dict] = Field(None, description="Indicates the quantity and duration of the medication to be supplied")
    substitution: Optional[dict] = Field(None, description="Any restrictions on medication substitution")
    reason: Optional[List[str]] = Field(None, description="Clinical reason or indication")
    note: Optional[List[str]] = Field(None, description="Information about the prescription")
    createdAt: datetime = Field(default_factory=datetime.utcnow)
    updatedAt: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        json_schema_extra = {
            "example": {
                "patient": "patient-123",
                "prescriber": "practitioner-456",
                "status": "active",
                "intent": "order",
                "medicationCodeableConcept": {"text": "Aspirin"},
                "dosageInstruction": [{"text": "Take one tablet twice daily"}],
            }
        }


class Prescription(BaseModel):
    """Extended Prescription model combining MedicationRequest with additional fields."""
    medicationRequest: MedicationRequest
    refillsRemaining: Optional[int] = Field(None, description="Number of refills remaining")
    expiresAt: Optional[datetime] = Field(None, description="When this prescription expires")

    class Config:
        json_schema_extra = {
            "example": {
                "medicationRequest": {
                    "patient": "patient-123",
                    "prescriber": "practitioner-456",
                    "status": "active",
                    "intent": "order",
                },
                "refillsRemaining": 3,
            }
        }
