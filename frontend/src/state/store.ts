// frontend/src/state/store.ts
import { create } from 'zustand';
import apiClient from '../api/client';

interface User {
  id: number;
  email: string;
  full_name?: string;
}

interface AuthState {
  isAuthenticated: boolean;
  user: User | null;
  checkAuth: () => Promise<void>;
  login: () => Promise<void>;
  logout: () => Promise<void>;
}

export const useAuthStore = create<AuthState>((set) => ({
  isAuthenticated: false,
  user: null,
  checkAuth: async () => {
    try {
      const response = await apiClient.get('/auth/me');
      set({ isAuthenticated: true, user: response.data });
    } catch (error) {
      set({ isAuthenticated: false, user: null });
    }
  },
  login: async () => {
    try {
      const response = await apiClient.get('/auth/me');
      set({ isAuthenticated: true, user: response.data });
    } catch (error) {
      console.error("Login successful but failed to fetch user details", error);
      set({ isAuthenticated: true, user: null });
    }
  },
  logout: async () => {
    try {
      await apiClient.post('/auth/logout');
    } catch (error) {
      console.error("Logout failed", error);
    }
    set({ isAuthenticated: false, user: null });
  },
}));

interface GmailAccount {
  id: number;
  email: string;
  is_oauth: boolean;
}

interface LinkedAccountState {
  linkedAccounts: GmailAccount[];
  setLinkedAccounts: (accounts: GmailAccount[]) => void;
  fetchLinkedAccounts: () => Promise<void>;
}

export const useLinkedAccountStore = create<LinkedAccountState>((set) => ({
  linkedAccounts: [],
  setLinkedAccounts: (accounts) => set({ linkedAccounts: accounts }),
  fetchLinkedAccounts: async () => {
    try {
      const response = await apiClient.get('/config/accounts');
      set({ linkedAccounts: response.data });
    } catch (error) {
      console.error("Failed to fetch linked accounts", error);
    }
  },
}));

interface ImportJob {
  id: number;
  gmail_account_id: number;
  status: string;
  processed_emails: number;
  total_emails: number;
  message?: string;
  progress?: number;
}

interface ImportJobState {
  importJobs: ImportJob[];
  addImportJob: (job: ImportJob) => void;
  updateImportJobStatus: (jobId: number, status: string, processed: number, total: number, message?: string) => void;
}

export const useImportJobStore = create<ImportJobState>((set) => ({
  importJobs: [],
  addImportJob: (job) => set((state) => ({ importJobs: [...state.importJobs, job] })),
  updateImportJobStatus: (jobId, status, processed, total, message) =>
    set((state) => ({
      importJobs: state.importJobs.map((job) =>
        job.id === jobId
          ? {
              ...job,
              status,
              processed_emails: processed,
              total_emails: total,
              message,
              progress: total > 0 ? (processed / total) * 100 : 0,
            }
          : job
      ),
    })),
}));