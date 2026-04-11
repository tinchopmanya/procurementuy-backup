from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.dependencies.task import get_workflow_task_mutation_service, get_workflow_task_query_service
from app.schemas.task import WorkflowTaskItem, WorkflowTaskStatusUpdateRequest, WorkflowTasksResponse
from app.services.task import WorkflowTaskMutationService, WorkflowTaskQueryService

router = APIRouter()


@router.get("/tasks", response_model=WorkflowTasksResponse)
def list_tasks(
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0, le=5000),
    order: str = Query(default="updated_desc"),
    service: WorkflowTaskQueryService = Depends(get_workflow_task_query_service),
) -> WorkflowTasksResponse:
    return WorkflowTasksResponse(items=service.list_tasks(limit=limit, offset=offset, order=order))


@router.patch("/tasks/{task_id}", response_model=WorkflowTaskItem)
def update_task_status(
    task_id: str,
    request: WorkflowTaskStatusUpdateRequest,
    service: WorkflowTaskMutationService = Depends(get_workflow_task_mutation_service),
) -> WorkflowTaskItem:
    try:
        return service.update_status(task_id, request.status)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"status": "error", "service": "postgres", "detail": str(exc)},
        ) from exc
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "service": "postgres", "detail": str(exc)},
        ) from exc
