from app.services.task import WorkflowTaskMutationService, WorkflowTaskQueryService
from procurement_db.session import db_session_manager


def get_workflow_task_query_service() -> WorkflowTaskQueryService:
    return WorkflowTaskQueryService(db_session_manager)


def get_workflow_task_mutation_service() -> WorkflowTaskMutationService:
    return WorkflowTaskMutationService(db_session_manager)
