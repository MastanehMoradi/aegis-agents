class DiagnosisValidator:

    def validate(
        self,
        investigation: dict,
        diagnosis: dict,
    ) -> list[str]:

        errors = []

        if (
            diagnosis.get("incident_id")
            != investigation.get("incident_id")
        ):
            errors.append("Incident ID mismatch.")

        valid_ids = {
            item["evidence_id"]
            for item in investigation.get("evidence", [])
        }

        referenced_ids = set(
            diagnosis.get("supporting_evidence_ids", [])
        ) | set(
            diagnosis.get("contradicting_evidence_ids", [])
        )

        invalid_ids = referenced_ids - valid_ids

        if invalid_ids:
            errors.append(
                f"Invalid evidence references: {sorted(invalid_ids)}"
            )

        return errors