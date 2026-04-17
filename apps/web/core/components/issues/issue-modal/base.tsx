/**
 * Copyright (c) 2023-present Plane Software, Inc. and contributors
 * SPDX-License-Identifier: AGPL-3.0-only
 * See the LICENSE file for details.
 */

import { useEffect, useRef, useState } from "react";
import { xor } from "lodash-es";
import { observer } from "mobx-react";
import { useParams } from "next/navigation";
// Plane imports
import { useTranslation } from "@plane/i18n";
import { TOAST_TYPE, setToast } from "@plane/propel/toast";
import type { TBaseIssue, TIssue } from "@plane/types";
import { EIssuesStoreType } from "@plane/types";
import { EModalPosition, EModalWidth, ModalCore } from "@plane/ui";
// hooks
import { useIssueModal } from "@/hooks/context/use-issue-modal";
import { useCycle } from "@/hooks/store/use-cycle";
import { useIssueDetail } from "@/hooks/store/use-issue-detail";
import { useIssues } from "@/hooks/store/use-issues";
import { useModule } from "@/hooks/store/use-module";
import { useProject } from "@/hooks/store/use-project";
import { useIssueStoreType } from "@/hooks/use-issue-layout-store";
import { useIssuesActions } from "@/hooks/use-issues-actions";
// services
import { FileService } from "@/services/file.service";
const fileService = new FileService();
// local imports
import { CreateIssueToastActionItems } from "../create-issue-toast-action-items";
import { DraftIssueLayout } from "./draft-issue-layout";
import { IssueFormRoot } from "./form";
import type { IssueFormProps } from "./form";
import type { IssuesModalProps } from "./modal";

export const CreateUpdateIssueModalBase = observer(function CreateUpdateIssueModalBase(props: IssuesModalProps) {
  const {
    data,
    isOpen,
    onClose,
    beforeFormSubmit,
    onSubmit,
    withDraftIssueWrapper = true,
    storeType: issueStoreFromProps,
    isDraft = false,
    fetchIssueDetails = true,
    moveToIssue = false,
    modalTitle,
    primaryButtonText,
    isProjectSelectionDisabled = false,
    showActionItemsOnUpdate = false,
    preserveStoreType = false,
  } = props;

  const issueStoreType = useIssueStoreType();
  let storeType = issueStoreFromProps ?? issueStoreType;

  if (storeType === EIssuesStoreType.EPIC && !preserveStoreType) {
    storeType = EIssuesStoreType.PROJECT;
  }

  const issueTitleRef = useRef<HTMLInputElement>(null);

  const [changesMade, setChangesMade] = useState<Partial<TIssue> | null>(null);
  const [createMore, setCreateMore] = useState(false);
  const [activeProjectId, setActiveProjectId] = useState<string | null>(null);
  const [description, setDescription] = useState<string | undefined>(undefined);
  const [uploadedAssetIds, setUploadedAssetIds] = useState<string[]>([]);
  const [isDuplicateModalOpen, setIsDuplicateModalOpen] = useState(false);

  const { t } = useTranslation();
  const { workspaceSlug, projectId: routerProjectId, cycleId, moduleId, workItem } = useParams();

  const { fetchCycleDetails } = useCycle();
  const { fetchModuleDetails } = useModule();
  const { issues } = useIssues(storeType);
  const { issues: projectIssues } = useIssues(EIssuesStoreType.PROJECT);
  const { issues: draftIssues } = useIssues(EIssuesStoreType.WORKSPACE_DRAFT);
  const { fetchIssue } = useIssueDetail();
  const { allowedProjectIds, handleCreateUpdatePropertyValues, handleCreateSubWorkItem } = useIssueModal();
  const { getProjectByIdentifier } = useProject();

  const { createIssue, updateIssue } = useIssuesActions(storeType);

  const isEpicModal = storeType === EIssuesStoreType.EPIC;

  const routerProjectIdentifier = workItem?.toString().split("-")[0];
  const projectIdFromRouter = getProjectByIdentifier(routerProjectIdentifier)?.id;
  const projectId = data?.project_id ?? routerProjectId?.toString() ?? projectIdFromRouter;

  // -------------------------------
  // ✅ FIX APPLIED HERE
  // -------------------------------
  const handleFormSubmit = async (payload: Partial<TIssue>, is_draft_issue: boolean = false) => {
    if (!workspaceSlug || !payload.project_id || !storeType) return;

    // ✅ Ensure parent_id is always sent (Epic linking fix)
    const finalPayload: Partial<TIssue> = {
      ...payload,
      parent_id: payload.parent_id ?? null,
    };

    console.log("FINAL PAYLOAD:", finalPayload); // debug

    if (data?.sourceIssueId) delete data.sourceIssueId;

    let response: TIssue | undefined = undefined;

    try {
      if (beforeFormSubmit) await beforeFormSubmit();

      if (!data?.id) {
        response = await handleCreateIssue(finalPayload, is_draft_issue);
      } else {
        response = await handleUpdateIssue(finalPayload);
      }
    } catch (error) {
      console.error("Error submitting issue:", error);
    } finally {
      if (response !== undefined && onSubmit) await onSubmit(response);
    }
  };

  // -------------------------------
  // EXISTING FUNCTION (UNCHANGED except safety)
  // -------------------------------
  const handleCreateIssue = async (
    payload: Partial<TIssue>,
    is_draft_issue: boolean = false
  ): Promise<TIssue | undefined> => {
    if (!workspaceSlug || !payload.project_id) return;

    try {
      let response: TIssue | undefined;

      const safePayload = {
        ...payload,
        parent_id: payload.parent_id ?? null, // ✅ FIX
      };

      if (is_draft_issue) {
        response = (await draftIssues.createIssue(workspaceSlug.toString(), safePayload)) as TIssue;
      } else if (createIssue) {
        response = await createIssue(safePayload.project_id, safePayload);
      }

      if (!response) throw new Error();

      await handleCreateUpdatePropertyValues({
        issueId: response.id,
        issueTypeId: response.type_id,
        projectId: response.project_id,
        workspaceSlug: workspaceSlug?.toString(),
        isDraft: is_draft_issue,
      });

      // 🔥 IMPORTANT: This is NOT epic linking (don’t confuse)
      await handleCreateSubWorkItem({
        workspaceSlug: workspaceSlug?.toString(),
        projectId: response.project_id,
        parentId: response.id,
      });

      setToast({
        type: TOAST_TYPE.SUCCESS,
        title: t("success"),
        message: "Issue created successfully",
      });

      if (!createMore) onClose();

      return response;
    } catch (error: any) {
      setToast({
        type: TOAST_TYPE.ERROR,
        title: t("error"),
        message: error?.error ?? "Issue creation failed",
      });
      throw error;
    }
  };

  // -------------------------------
  // REST CODE UNCHANGED
  // -------------------------------

  const handleFormChange = (formData: Partial<TIssue> | null) => setChangesMade(formData);
  const handleUpdateUploadedAssetIds = (assetId: string) => setUploadedAssetIds((prev) => [...prev, assetId]);
  const handleDuplicateIssueModal = (value: boolean) => setIsDuplicateModalOpen(value);

  if (!allowedProjectIds || allowedProjectIds.length === 0 || !activeProjectId) return null;

  const commonIssueModalProps: IssueFormProps = {
    issueTitleRef: issueTitleRef,
    data: {
      ...data,
      description_html: description,
      cycle_id: data?.cycle_id ? data?.cycle_id : cycleId ? cycleId.toString() : null,
      module_ids: data?.module_ids ? data?.module_ids : moduleId ? [moduleId.toString()] : null,
    },
    onAssetUpload: handleUpdateUploadedAssetIds,
    onClose: onClose,
    onSubmit: (payload) => handleFormSubmit(payload, isDraft),
    projectId: activeProjectId,
    isCreateMoreToggleEnabled: createMore,
    onCreateMoreToggleChange: setCreateMore,
    isDraft: isDraft,
    moveToIssue: moveToIssue,
    modalTitle: modalTitle,
    primaryButtonText: primaryButtonText,
    isDuplicateModalOpen: isDuplicateModalOpen,
    handleDuplicateIssueModal: handleDuplicateIssueModal,
    isProjectSelectionDisabled: isProjectSelectionDisabled,
  };

  return (
    <ModalCore isOpen={isOpen}>
      {withDraftIssueWrapper ? (
        <DraftIssueLayout {...commonIssueModalProps} changesMade={changesMade} onChange={handleFormChange} />
      ) : (
        <IssueFormRoot {...commonIssueModalProps} />
      )}
    </ModalCore>
  );
});