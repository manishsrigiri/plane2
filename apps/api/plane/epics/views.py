from django.db.models import Count
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response
import json
from django.core.serializers.json import DjangoJSONEncoder
from django.utils import timezone

# Module imports
from plane.app.views.base import BaseViewSet
from plane.app.permissions import ProjectEntityPermission
from plane.api.serializers.issue import IssueLiteSerializer, IssueCreateSerializer
from plane.bgtasks.issue_activities_task import issue_activity
from plane.bgtasks.issue_description_version_task import issue_description_version_task
from plane.bgtasks.webhook_task import model_activity
from plane.utils.host import base_host

from .models import ProjectEpic, EpicIssue, ProjectEpicDescriptionVersion
from .serializers import ProjectEpicSerializer, EpicIssueSerializer, ProjectEpicDescriptionVersionSerializer


class EpicViewSet(BaseViewSet):
    """CRUD API for epics."""

    model = ProjectEpic
    serializer_class = ProjectEpicSerializer
    permission_classes = [ProjectEntityPermission]

    def get_queryset(self):
        queryset = self.model.objects.filter(
            project_id=self.kwargs.get("project_id")
        ).annotate(issues_count=Count("epic_issues")).order_by("-created_at")

        # Basic filtering for common frontend query params
        status_filter = self.request.query_params.get("status")
        if status_filter:
            queryset = queryset.filter(status=status_filter)

        # Handle state_id as an alias for status in filters
        state_id_filter = self.request.query_params.get("state_id")
        if state_id_filter:
            queryset = queryset.filter(status=state_id_filter)

        created_by = self.request.query_params.get("created_by")
        if created_by:
            queryset = queryset.filter(created_by_id=created_by)

        return queryset

    def list(self, request, slug, project_id):
        queryset = self.get_queryset()
        return self.paginate(
            request=request,
            queryset=queryset,
            on_results=lambda epics: self.get_serializer(epics, many=True).data,
        )

    def perform_create(self, serializer):
        from plane.db.models import Workspace
        workspace = Workspace.objects.get(slug=self.workspace_slug)
        epic = serializer.save(
            project_id=self.project_id,
            workspace_id=workspace.id,
        )
        # Log the first version of the description
        ProjectEpicDescriptionVersion.log_epic_description_version(epic, self.request.user)

    def perform_update(self, serializer):
        instance = self.get_object()
        old_description = instance.description
        epic = serializer.save()
        # Log new version if description changed
        if old_description != epic.description:
            ProjectEpicDescriptionVersion.log_epic_description_version(epic, self.request.user)

    @action(detail=True, methods=["get", "post"], url_path="issues")
    def issues(self, request, slug, project_id, pk=None):
        if request.method == "GET":
            epic_issues = EpicIssue.objects.filter(
                epic_id=pk, workspace__slug=slug, project_id=project_id
            ).select_related("issue")
            serializer = EpicIssueSerializer(epic_issues, many=True)
            return Response(serializer.data, status=status.HTTP_200_OK)

        if request.method == "POST":
            issue_ids = request.data.get("sub_issue_ids", [])
            # Also support single issue_id for backward compatibility
            if not issue_ids and request.data.get("issue_id"):
                issue_ids = [request.data.get("issue_id")]

            if not issue_ids:
                return Response(
                    {"error": "sub_issue_ids is required"}, status=status.HTTP_400_BAD_REQUEST
                )

            responses = []
            for issue_id in issue_ids:
                epic_issue, created = EpicIssue.objects.get_or_create(
                    epic_id=pk,
                    issue_id=issue_id,
                    workspace__slug=slug,
                    project_id=project_id,
                )
                responses.append(EpicIssueSerializer(epic_issue).data)

            return Response(responses, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="tasks")
    def tasks(self, request, slug, project_id, pk=None):
        """Create a new issue and link it to the epic in one step"""
        try:
            from plane.db.models import Project, Workspace
            from plane.app.serializers import IssueCreateSerializer
            
            # Get the epic
            epic = ProjectEpic.objects.get(pk=pk, project_id=project_id)
            project = Project.objects.get(pk=project_id)
            
            # Create the issue with epic_id in the request data
            issue_data = request.data.copy()
            issue_data['epic_id'] = str(pk)
            
            serializer = IssueCreateSerializer(
                data=issue_data,
                context={
                    "project_id": project_id,
                    "workspace_id": project.workspace_id,
                    "default_assignee_id": project.default_assignee_id,
                    "create_epic": False,
                },
            )
            
            if serializer.is_valid():
                serializer.save()
                issue_id = serializer.data.get("id")
                
                # Link the issue to the epic
                epic_issue, created = EpicIssue.objects.get_or_create(
                    epic_id=pk,
                    issue_id=issue_id,
                    workspace__slug=slug,
                    project_id=project_id,
                )
                
                # Track the issue activity
                issue_activity.delay(
                    type="issue.activity.created",
                    requested_data=json.dumps(request.data, cls=DjangoJSONEncoder),
                    actor_id=str(request.user.id),
                    issue_id=str(issue_id),
                    project_id=str(project_id),
                    current_instance=None,
                    epoch=int(timezone.now().timestamp()),
                    notification=True,
                    origin=base_host(request=request, is_app=True),
                )
                
                # Send model activity
                model_activity.delay(
                    model_name="issue",
                    model_id=str(issue_id),
                    requested_data=request.data,
                    current_instance=None,
                    actor_id=request.user.id,
                    slug=slug,
                    origin=base_host(request=request, is_app=True),
                )
                
                # Log issue description version
                issue_description_version_task.delay(
                    updated_issue=json.dumps(request.data, cls=DjangoJSONEncoder),
                    issue_id=str(issue_id),
                    user_id=request.user.id,
                    is_creating=True,
                )
                
                return Response(EpicIssueSerializer(epic_issue).data, status=status.HTTP_201_CREATED)
            
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
            
        except ProjectEpic.DoesNotExist:
            return Response({"error": "Epic not found"}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=["get"], url_path="description-versions")
    def description_versions(self, request, slug, project_id, pk=None):
        versions = ProjectEpicDescriptionVersion.objects.filter(
            epic_id=pk,
            project_id=project_id,
            workspace__slug=slug,
        ).order_by("-created_at")

        return self.paginate(
            request=request,
            queryset=versions,
            on_results=lambda results: ProjectEpicDescriptionVersionSerializer(results, many=True).data
        )

    @action(detail=True, methods=["get"], url_path="description-versions/(?P<version_id>[^/.]+)")
    def description_version_detail(self, request, slug, project_id, pk=None, version_id=None):
        version = ProjectEpicDescriptionVersion.objects.get(
            pk=version_id,
            epic_id=pk,
            project_id=project_id,
            workspace__slug=slug,
        )
        serializer = ProjectEpicDescriptionVersionSerializer(version)
        return Response(serializer.data, status=status.HTTP_200_OK)
