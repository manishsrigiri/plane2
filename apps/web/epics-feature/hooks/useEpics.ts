import useSWR from 'swr';
import epicService from '../services/epic.service';
import type { Epic } from '../services/epic.service';

export const useEpics = (workspaceSlug?: string, projectId?: string) => {
  const { data, error, isLoading, mutate } = useSWR<Epic[]>(
    workspaceSlug && projectId ? `/api/workspaces/${workspaceSlug}/projects/${projectId}/epics/` : null,
    () => epicService.getEpics(workspaceSlug!, projectId!)
  );

  return {
    epics: Array.isArray(data) ? data : (data as any)?.results || [],
    isLoading,
    error,
    mutate,
  };
};
