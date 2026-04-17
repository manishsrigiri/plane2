from rest_framework import serializers
from django.db.models import Count, Q

# Module imports
from plane.api.serializers.base import BaseSerializer
from plane.api.serializers.issue import IssueLiteSerializer
from plane.db.models import State

from .models import ProjectEpic, EpicIssue, ProjectEpicDescriptionVersion, EpicAssignee


class EpicAssigneeSerializer(BaseSerializer):
    """Serializer for epic assignees with user details"""
    assignee_detail = serializers.SerializerMethodField()

    class Meta:
        model = EpicAssignee
        fields = ("id", "assignee", "assignee_detail", "created_at")
        read_only_fields = ["id", "created_at"]

    def get_assignee_detail(self, obj):
        return {
            "id": str(obj.assignee.id),
            "name": obj.assignee.display_name or obj.assignee.username,
            "email": obj.assignee.email,
            "avatar": obj.assignee.avatar if hasattr(obj.assignee, 'avatar') else None,
        }


class ProjectEpicLiteSerializer(BaseSerializer):
    """Lightweight serializer for epic lists"""
    name = serializers.CharField(source="title")
    progress_percentage = serializers.SerializerMethodField()

    class Meta:
        model = ProjectEpic
        fields = ["id", "name", "status", "progress_percentage"]
        read_only_fields = ["id", "status"]

    def get_progress_percentage(self, obj):
        """Calculate progress percentage"""
        total_issues = obj.epic_issues.count()
        if total_issues == 0:
            return 0
        completed_states = State.objects.filter(
            project=obj.project, group="completed"
        ).values_list("id", flat=True)
        completed_issues = obj.epic_issues.filter(
            issue__state_id__in=completed_states
        ).count()
        return round((completed_issues / total_issues) * 100, 2)


class ProjectEpicSerializer(BaseSerializer):
    """Complete serializer for epics with computed fields"""
    issues_count = serializers.IntegerField(read_only=True)
    total_issues = serializers.SerializerMethodField()
    completed_issues = serializers.SerializerMethodField()
    progress_percentage = serializers.SerializerMethodField()
    assignee_details = serializers.SerializerMethodField()
    name = serializers.CharField(source="title")
    sequence_id = serializers.IntegerField(source="id", read_only=True)
    state_id = serializers.CharField(source="status", read_only=True)
    is_epic = serializers.BooleanField(default=True, read_only=True)

    class Meta:
        model = ProjectEpic
        fields = [
            "id", "name", "sequence_id", "description", "status", "state_id", 
            "priority", "start_date", "due_date", "color", "is_epic",
            "total_issues", "completed_issues", "progress_percentage",
            "assignee_details", "issues_count", "created_at", "updated_at",
            "created_by", "updated_by", "workspace", "project"
        ]
        read_only_fields = ["id", "workspace", "project", "created_at", "updated_at", "created_by", "updated_by"]
        extra_kwargs = {
            "title": {
                "error_messages": {
                    "blank": "Epic title cannot be blank.",
                    "required": "Epic title is required.",
                }
            },
            "description": {
                "required": False,
                "allow_null": True,
                "allow_blank": True,
            },
        }

    def get_total_issues(self, obj):
        """Count total issues linked to epic"""
        return obj.epic_issues.count()

    def get_completed_issues(self, obj):
        """Count completed issues (status Done)"""
        completed_states = State.objects.filter(
            project=obj.project, group="completed"
        ).values_list("id", flat=True)
        return obj.epic_issues.filter(issue__state_id__in=completed_states).count()

    def get_progress_percentage(self, obj):
        """Calculate progress percentage"""
        total_issues = obj.epic_issues.count()
        if total_issues == 0:
            return 0
        completed_issues = self.get_completed_issues(obj)
        return round((completed_issues / total_issues) * 100, 2)

    def get_assignee_details(self, obj):
        """Get nested assignee information"""
        assignees = obj.assignees.all()
        return [
            {
                "id": str(assignee.id),
                "name": assignee.display_name or assignee.username,
                "email": assignee.email,
                "avatar": assignee.avatar if hasattr(assignee, 'avatar') else None,
            }
            for assignee in assignees
        ]

    def validate_title(self, value):
        title = value.strip()
        if len(title) < 3:
            raise serializers.ValidationError("Epic title must be at least 3 characters long.")
        return title


class EpicIssueSerializer(BaseSerializer):
    """Serializer for issues linked to an epic"""
    epic_detail = ProjectEpicSerializer(source="epic", read_only=True)
    issue_detail = IssueLiteSerializer(source="issue", read_only=True)

    class Meta:
        model = EpicIssue
        fields = "__all__"
        read_only_fields = ["id", "workspace", "project", "created_at", "updated_at", "created_by", "updated_by"]


class ProjectEpicDescriptionVersionSerializer(BaseSerializer):
    """Serializer for epic description versions"""
    class Meta:
        model = ProjectEpicDescriptionVersion
        fields = "__all__"
        read_only_fields = ["id", "workspace", "project", "created_at", "updated_at", "created_by", "updated_by"]
