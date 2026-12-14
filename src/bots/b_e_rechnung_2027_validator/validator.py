import json
import datetime

class ERechnungValidator:
    """Core logic for German E-Invoice compliance and deadline calculation."""
    
    THRESHOLD_EUR = 800000
    
    MANDATORY_BT_FIELDS = [
        "BT-1",   # Invoice number
        "BT-2",   # Invoice issue date
        "BT-24",  # Seller name
        "BT-31",  # Seller VAT identifier
        "BT-44",  # Buyer name
        "BT-112"  # Invoice total amount with VAT
    ]

    @staticmethod
    def calculate_deadline(revenue_prior_year):
        """Determines the mandate deadline based on revenue."""
        if revenue_prior_year > ERechnungValidator.THRESHOLD_EUR:
            return {
                "deadline": "2027-01-01",
                "status": "Mandatory",
                "reason": f"Revenue {revenue_prior_year} EUR exceeds {ERechnungValidator.THRESHOLD_EUR} EUR threshold."
            }
        else:
            return {
                "deadline": "2028-01-01",
                "status": "Grace Period",
                "reason": f"Revenue {revenue_prior_year} EUR is within the grace period threshold."
            }

    @staticmethod
    def validate_payload(payload):
        """Validates payload against EN 16931 and UStG §14 requirements."""
        errors = []
        warnings = []
        
        # Check for mandatory BT fields
        for field in ERechnungValidator.MANDATORY_BT_FIELDS:
            if field not in payload or not payload[field]:
                if field == "BT-31":
                    errors.append("UStG §14 Violation: Missing Seller VAT ID (BT-31). Mandatory for German tax compliance.")
                else:
                    errors.append(f"EN 16931 Violation: Missing mandatory field {field}.")
        
        is_valid = len(errors) == 0
        
        return {
            "is_valid": is_valid,
            "errors": errors,
            "warnings": warnings,
            "timestamp": datetime.datetime.now().isoformat(),
            "compliance_standard": "EN 16931 / XRechnung / ZUGFeRD"
        }

def process_request(data):
    """Main entry point for processing JSON requests."""
    result = {}
    if "revenue" in data:
        result["deadline_report"] = ERechnungValidator.calculate_deadline(data["revenue"])
    
    if "payload" in data:
        result["validation_report"] = ERechnungValidator.validate_payload(data["payload"])
        
    return result