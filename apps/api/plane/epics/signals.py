# Copyright (c) 2023-present Plane Software, Inc. and contributors
# SPDX-License-Identifier: AGPL-3.0-only
# See the LICENSE file for details.

from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from plane.db.models import Issue, State
from .models import ProjectEpic, EpicIssue


@receiver(post_save, sender=Issue)
def update_epic_status_on_issue_update(sender, instance, created, **kwargs):
    """
    Update epic status when an issue linked to it changes status.
    Rules:
    - If ALL issues are "Done" → Epic status becomes "Done"
    - If ANY issue is "In Progress" → Epic status becomes "In Progress"
    - If ALL issues are "To Do" → Epic status becomes "To Do"
    """
    try:
        # Check if this issue is linked to any epic
        epic_issues = EpicIssue.objects.filter(issue=instance).select_related("epic")
        
        for epic_issue in epic_issues:
            epic = epic_issue.epic
            if not epic:
                continue
            
            # Get all linked issues for this epic
            linked_issues = EpicIssue.objects.filter(epic=epic).values_list(
                "issue_id", flat=True
            )
            
            if not linked_issues:
                continue
            
            # Get the state groups for all linked issues
            issues = Issue.objects.filter(id__in=linked_issues).select_related("state")
            
            if not issues:
                continue
            
            state_groups = [issue.state.group if issue.state else None for issue in issues]
            
            # Determine new epic status based on linked issues
            new_status = determine_epic_status(state_groups)
            
            # Update epic status if it changed
            if new_status and epic.status != new_status:
                epic.status = new_status
                epic.save(update_fields=["status", "updated_at"])
                
    except Exception as e:
        # Log the exception but don't break the signal chain
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Error updating epic status: {str(e)}")


@receiver(post_delete, sender=EpicIssue)
def update_epic_status_on_issue_unlink(sender, instance, **kwargs):
    """
    Update epic status when an issue is unlinked from it.
    """
    try:
        epic = instance.epic
        if not epic:
            return
        
        # Get remaining linked issues
        linked_issues = EpicIssue.objects.filter(epic=epic).values_list(
            "issue_id", flat=True
        )
        
        if not linked_issues:
            # No more issues linked, reset epic to To Do
            if epic.status != ProjectEpic.Status.TODO:
                epic.status = ProjectEpic.Status.TODO
                epic.save(update_fields=["status", "updated_at"])
            return
        
        # Get the state groups for remaining linked issues
        issues = Issue.objects.filter(id__in=linked_issues).select_related("state")
        state_groups = [issue.state.group if issue.state else None for issue in issues]
        
        # Determine new epic status
        new_status = determine_epic_status(state_groups)
        
        # Update epic status if it changed
        if new_status and epic.status != new_status:
            epic.status = new_status
            epic.save(update_fields=["status", "updated_at"])
            
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Error updating epic status on issue unlink: {str(e)}")


def determine_epic_status(state_groups):
    """
    Determine the appropriate epic status based on linked issue states.
    
    Rules:
    - If ALL issues are "completed" → Epic status is "done"
    - If ANY issue is "started" → Epic status is "in_progress"
    - Otherwise → Epic status is "todo"
    """
    if not state_groups:
        return ProjectEpic.Status.TODO
    
    # Filter out None values
    valid_groups = [group for group in state_groups if group is not None]
    
    if not valid_groups:
        return ProjectEpic.Status.TODO
    
    # Check if any issue is in progress
    if "started" in valid_groups:
        return ProjectEpic.Status.IN_PROGRESS
    
    # Check if all issues are completed
    if all(group == "completed" for group in valid_groups):
        return ProjectEpic.Status.DONE
    
    # Default to todo
    return ProjectEpic.Status.TODO
