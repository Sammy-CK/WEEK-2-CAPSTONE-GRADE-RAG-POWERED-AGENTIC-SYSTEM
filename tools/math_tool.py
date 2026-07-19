from langchain_core.tools import tool


@tool
def calculate_medication_volume(dose_mg: float, patients: int) -> str:
    """Calculates total medication volume (mg) needed for a group of patients.

    Use this tool when asked to compute medication totals or diagnostic dose volumes.
    Args:
        dose_mg: prescribed dose per patient in milligrams
        patients: number of patients receiving the dose
    """
    try:
        if dose_mg <= 0:
            return "Error: dose_mg must be greater than zero."
        if patients <= 0:
            return "Error: patients must be greater than zero."
        total_mg = dose_mg * patients
        return f"Total medication volume required: {total_mg:.1f} mg for {patients} patients."
    except Exception as error:
        return f"Error computing medication volume: {error}"
