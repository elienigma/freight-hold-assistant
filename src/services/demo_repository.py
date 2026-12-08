from src.services.shipments import ShipmentRepository


DEMO_JOB_ID = "IM999999"
DEMO_CUSTOMER = "Demo Logistics A"


class DemoShipmentRepository(ShipmentRepository):

    def __init__(self):

        super().__init__()

        if DEMO_JOB_ID in self.jobs:
            raise RuntimeError("Demo reference collision")

        self.jobs[DEMO_JOB_ID] = {
            "job_id": DEMO_JOB_ID,
            "customer": DEMO_CUSTOMER,
            "direction": "import",
            "status": "HLD",
            "bl_number": "DEMO999999",
        }

    def get_shipment(self, job_id):

        if job_id != DEMO_JOB_ID:
            return super().get_shipment(job_id)

        return {
            "job": self.jobs[DEMO_JOB_ID],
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
