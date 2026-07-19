"""PII masking middleware — Kenya Data Protection Act (2019) compliance."""

import re
from typing import TypedDict


class MaskingResult(TypedDict):
    compliant_payload: str
    secure_vault: dict[str, str]


class PrivacyCompliancePipeline:
    """Mask phone numbers and emails before LLM calls; de-mask on output."""

    def __init__(self) -> None:
        # Kenyan mobile: +2547xxxxxxxx or 07xxxxxxxx / 01xxxxxxxx
        self.phone_pattern = re.compile(r"(?:\+254|0)[17]\d{8}")
        self.email_pattern = re.compile(
            r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"
        )

    def transform_and_mask_payload(self, raw_patient_input: str) -> MaskingResult:
        """Replace PII with placeholder tokens; store originals in local vault."""
        masked_text = raw_patient_input
        extracted_pii_vault: dict[str, str] = {}

        for index, match in enumerate(self.phone_pattern.findall(masked_text)):
            token_id = f"[MASKED_PHONE_{index + 1}]"
            extracted_pii_vault[token_id] = match
            masked_text = masked_text.replace(match, token_id, 1)

        for index, match in enumerate(self.email_pattern.findall(masked_text)):
            token_id = f"[MASKED_EMAIL_{index + 1}]"
            extracted_pii_vault[token_id] = match
            masked_text = masked_text.replace(match, token_id, 1)

        return {
            "compliant_payload": masked_text,
            "secure_vault": extracted_pii_vault,
        }

    def demask_response_payload(
        self, raw_model_output: str, secure_vault: dict[str, str]
    ) -> str:
        """Re-inject original credentials into approved output for local display."""
        demasked_text = raw_model_output
        for token_id, original_value in secure_vault.items():
            demasked_text = demasked_text.replace(token_id, original_value)
        return demasked_text
