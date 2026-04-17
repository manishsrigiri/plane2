from django.db import models
from django.conf import settings

# Module imports
from plane.db.models import ProjectBaseModel


class ProjectEpic(ProjectBaseModel):
    class Status(models.TextChoices):
        TODO = "todo", "Todo"
        IN_PROGRESS = "in_progress", "In Progress"
        DONE = "done", "Done"

    class Priority(models.TextChoices):
        URGENT = "urgent", "Urgent"
        HIGH = "high", "High"
        MEDIUM = "medium", "Medium"
        LOW = "low", "Low"
        NONE = "none", "None"

    id = models.BigAutoField(primary_key=True)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.TODO)
    priority = models.CharField(max_length=20, choices=Priority.choices, default=Priority.NONE)
    start_date = models.DateField(null=True, blank=True)
    due_date = models.DateField(null=True, blank=True)
    color = models.CharField(max_length=7, default="#5E72E4", blank=True)  # Hex color code
    assignees = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name="epic_assignees",
        through="EpicAssignee",
        through_fields=("epic", "assignee"),
    )

    class Meta:
        ordering = ["-created_at"]
        db_table = "plane_epics"

    def __str__(self):
        return self.title


class EpicIssue(ProjectBaseModel):
    epic = models.ForeignKey(ProjectEpic, on_delete=models.CASCADE, related_name="epic_issues")
    issue = models.ForeignKey("db.Issue", on_delete=models.CASCADE, related_name="epic_issues")

    class Meta:
        unique_together = ["epic", "issue", "deleted_at"]
        db_table = "plane_epic_issues"
        ordering = ("-created_at",)

    def __str__(self):
        return f"{self.epic.title} - {self.issue.name}"


class EpicAssignee(ProjectBaseModel):
    epic = models.ForeignKey(ProjectEpic, on_delete=models.CASCADE, related_name="epic_assignees_through")
    assignee = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="epic_assignee_through")

    class Meta:
        unique_together = ["epic", "assignee", "deleted_at"]
        db_table = "plane_epic_assignees"
        ordering = ("-created_at",)

    def __str__(self):
        return f"{self.epic.title} - {self.assignee.username}"


class ProjectEpicDescriptionVersion(ProjectBaseModel):
    epic = models.ForeignKey(ProjectEpic, on_delete=models.CASCADE, related_name="description_versions")
    description_binary = models.BinaryField(null=True)
    description_html = models.TextField(blank=True, default="<p></p>")
    description_stripped = models.TextField(blank=True, null=True)
    description_json = models.JSONField(default=dict, blank=True)
    last_saved_at = models.DateTimeField(auto_now_add=True)
    owned_by = models.ForeignKey(
        "db.User",
        on_delete=models.CASCADE,
        related_name="epic_description_versions",
    )

    class Meta:
        verbose_name = "Project Epic Description Version"
        verbose_name_plural = "Project Epic Description Versions"
        db_table = "plane_epic_description_versions"
        ordering = ("-created_at",)

    @classmethod
    def log_epic_description_version(cls, epic, user):
        try:
            return cls.objects.create(
                workspace_id=epic.workspace_id,
                project_id=epic.project_id,
                created_by_id=epic.created_by_id,
                updated_by_id=epic.updated_by_id,
                owned_by=user,
                epic=epic,
                description_binary=None, # Not used for now
                description_html=epic.description or "",
                description_stripped=epic.description or "", # Simple strip for now
                description_json={},
            )
        except Exception:
            return None
