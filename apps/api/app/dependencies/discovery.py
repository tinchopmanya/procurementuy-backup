from app.services.discovery import DiscoveryGovernanceService
from procurement_db.session import db_session_manager
from worker.download_queue import DownloadQueueExecutionService


def get_discovery_governance_service() -> DiscoveryGovernanceService:
    return DiscoveryGovernanceService(db_session_manager)


def get_download_queue_execution_service() -> DownloadQueueExecutionService:
    return DownloadQueueExecutionService(db_session_manager)
