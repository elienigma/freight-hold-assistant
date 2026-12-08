from copy import deepcopy


DEMO_JOB_ID = "IM999999"
DEMO_CUSTOMER = "Demo Logistics A"


class IsolatedDemoRepository:
    """Synthetic records only. No private dataset access."""

    def __init__(self):

        self.jobs = {
            DEMO_JOB_ID: {
                "job_id": DEMO_JOB_ID,
                "customer": DEMO_CUSTOMER,
                "direction": "import",
                "status": "HLD",
                "bl_number": "DEMO999999",
            }
        }

        self.bl_index = {
            "DEMO999999": {DEMO_JOB_ID}
        }

        self.container_index = {}

    def find_jobs(self, reference):

        reference = str(reference).strip().upper()

        if reference in (
            DEMO_JOB_ID,
            "DEMO999999",
        ):
            return [DEMO_JOB_ID]

        return []

    def get_shipment(self, job_id):

        if job_id != DEMO_JOB_ID:
            return None

        return {
            "job": deepcopy(self.jobs[DEMO_JOB_ID]),
            "containers": [],
            "charges": [],
            "customs": [
                {
                    "JOBNO": DEMO_JOB_ID,
                    "CUSSTATUS": "SUB",
                    "SUBMITDT": "2026-11-19",
                    "APPRDT": None,
                }
            ],
            "permits": [
                {
                    "JOBNO": DEMO_JOB_ID,
                    "STATUS": "PND",
                    "APPLDT": "2026-11-19",
                    "APPRDT": None,
                }
            ],
            "tracker": [],
            "sources": {
                "customs": "Synthetic demo customs record",
                "permits": "Synthetic demo permit record",
            },
        }

    def search(self, reference):

        matches = self.find_jobs(reference)

        return {
            "status": "found" if matches else "not_found",
            "shipments": [
                self.get_shipment(job_id)
                for job_id in matches
            ],
        }
