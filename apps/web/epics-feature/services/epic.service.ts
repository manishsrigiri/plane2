import { API_BASE_URL } from "@plane/constants";
import { APIService } from "@/services/api.service";

export interface Epic {
  id: string;
  title: string;
  description: string;
  status: 'todo' | 'in_progress' | 'done';
  issues_count?: number;
}

export interface EpicIssue {
  id: string;
  epic: string;
  issue: string;
  issue_detail: {
    id: string;
    sequence_id: number;
    project_id: string;
    name?: string;
  };
}

type EpicIssuesApiResponse =
  | EpicIssue[]
  | {
      results?: EpicIssue[];
      sub_issues?: Array<{
        id: string;
        sequence_id: number;
        project_id: string;
        name?: string;
      }>;
    };

export class EpicService extends APIService {
  constructor() {
    super(API_BASE_URL);
  }

  private normalizeEpicIssues(epicId: string, data: EpicIssuesApiResponse | undefined): EpicIssue[] {
    if (!data) return [];

    const issues = Array.isArray(data) ? data : data.results || data.sub_issues || [];

    return issues.map((item: any) => {
      if (item?.issue_detail) return item as EpicIssue;

      return {
        id: item.id,
        epic: epicId,
        issue: item.id,
        issue_detail: {
          id: item.id,
          sequence_id: item.sequence_id,
          project_id: item.project_id,
          name: item.name,
        },
      };
    });
  }

  async getEpics(workspaceSlug: string, projectId: string): Promise<Epic[]> {
    return this.get(`/api/workspaces/${workspaceSlug}/projects/${projectId}/epics/`)
      .then((response) => response?.data?.results || response?.data)
      .catch((error) => {
        throw error?.response?.data;
      });
  }

  async createEpic(workspaceSlug: string, projectId: string, data: Partial<Epic>): Promise<Epic> {
    return this.post(`/api/workspaces/${workspaceSlug}/projects/${projectId}/epics/`, data)
      .then((response) => response?.data)
      .catch((error) => {
        throw error?.response?.data;
      });
  }

  async getEpicIssues(workspaceSlug: string, projectId: string, epicId: string): Promise<EpicIssue[]> {
    return this.get(`/api/workspaces/${workspaceSlug}/projects/${projectId}/epics/${epicId}/issues/`)
      .then((response) => this.normalizeEpicIssues(epicId, response?.data))
      .catch((error) => {
        throw error?.response?.data;
      });
  }

  async addIssueToEpic(workspaceSlug: string, projectId: string, epicId: string, issueId: string): Promise<EpicIssue> {
    return this.post(`/api/workspaces/${workspaceSlug}/projects/${projectId}/epics/${epicId}/issues/`, {
      sub_issue_ids: [issueId],
    })
      .then((response) => {
        const issues = this.normalizeEpicIssues(epicId, response?.data);
        return issues[0];
      })
      .catch((error) => {
        throw error?.response?.data;
      });
  }

  /** Create a new issue in the project, then immediately link it to this epic */
  async createTaskInEpic(
    workspaceSlug: string,
    projectId: string,
    epicId: string,
    taskName: string
  ): Promise<EpicIssue> {
    // Step 1: create a standard issue in the project
    const issue = await this.post(`/api/workspaces/${workspaceSlug}/projects/${projectId}/issues/`, {
      name: taskName,
      project: projectId,
    })
      .then((r) => r?.data)
      .catch((e) => { throw e?.response?.data; });

    // Step 2: link the new issue to the epic
    return this.addIssueToEpic(workspaceSlug, projectId, epicId, issue.id);
  }
}

const epicService = new EpicService();
export default epicService;
